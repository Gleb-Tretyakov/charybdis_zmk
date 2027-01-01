"""Check an Aim and a Work 2 build against the reference UF2 and the compiled device trees."""
from pathlib import Path
import re, struct, hashlib, sys

def payload(path):
    b = path.read_bytes()
    assert len(b) % 512 == 0 and len(b) > 1024
    raw = bytearray()
    for i in range(len(b)//512):
        row = b[i*512:(i+1)*512]
        assert struct.unpack_from('<8I', row) == (
            0x0A324655, 0x9E5D5157, 0x2000, 0x26000+256*i, 256, i, len(b)//512, 0xADA52840)
        assert row[508:] == struct.pack('<I', 0x0AB16F30)
        raw.extend(row[32:288])
    sp, pc = struct.unpack_from('<2I', raw)
    assert 0x20000000 < sp <= 0x20040000 and 0x26000 < pc < 0x26000+len(raw) and pc%2
    assert 0x26000+len(raw) <= 0xEC000
    return raw

def verify(root, name, side):
    z = root/side/'zephyr'
    f = root/f'{name}_{side.upper()}.uf2'
    assert f.read_bytes() == (z/'zmk.uf2').read_bytes()
    data, binary = payload(f), (z/'zmk.bin').read_bytes()
    assert data.startswith(binary) and 0 <= len(data)-len(binary) < 256
    cfg = dict(re.findall('^(CONFIG_\\w+)=(.*)$', (z/'.config').read_text(), re.M))
    assert cfg.get('CONFIG_ZMK_SPLIT_ROLE_CENTRAL') == ('y' if side=='right' else None)
    assert cfg['CONFIG_ZMK_BLE'] == 'y' and cfg['CONFIG_ZMK_IDLE_SLEEP_TIMEOUT']=='900000'
    if side=='right':
        assert cfg['CONFIG_PMW3610_ALT']=='y' and cfg['CONFIG_ZMK_SPLIT_BLE_CENTRAL_BATTERY_LEVEL_FETCHING']=='y'
        assert cfg['CONFIG_PMW3610_ALT_REPORT_INTERVAL_MIN']=='12'
    dts=(z/'zephyr.dts').read_text()
    km=dts.split('\n\tkeymap {')[1].split('\n\t};')[0]
    keys=[[s.strip() for s in re.findall('&[^&]+',row)] for row in re.findall('bindings = < (.*?) >;',km)]
    assert len(keys)==(11 if name=='work2' else 10) and all(len(row)==56 for row in keys)
    if name=='work2':
        assert keys[3][36]==keys[5][7]=='&bootloader'
        assert keys[0][0]=='&kp 0x70031' and keys[0][11]=='&kp 0x70030'
        assert keys[0][44:46]==['&kp 0x70036','&kp 0x70037']
        assert keys[0][48]=='&lang_agent 0x7 0x807002c' and keys[0][55]=='&mo 0x5'
        assert keys[0][12]=='&lt 0x9 0x7002b' and keys[5][26]=='&mo 0xa' and keys[5][48]=='&mo 0x8'
        assert keys[5][22]==keys[7][29]=='&kp 0x807000e'
        assert keys[7][9:11]==['&kp 0xa070015','&kp 0xe070015']
        assert keys[7][16]=='&kp 0x307000a' and keys[7][47]=='&kp 0x2070028'
        assert keys[5][14:16]==keys[7][14:16]==['&kp 0xc070050','&kp 0xc07004f']
        assert not any('&kp 0xa070004' in row for row in keys)
        assert '&zip_temp_layer ' not in dts and keys[6][13]=='&clear_profile 0x0 0x0'
        if side=='right':
            listener=dts.split('trackball_listener: trackball_listener {')[1].split('\n\t};')[0]
            assert 'process-next' not in listener and 'cpi = < 0x640 >;' in dts
            assert re.findall('zip_xy_scaler (0x. 0x.)',listener)==['0x1 0x2','0x1 0x6','0x3 0x4']
            assert 'zip_x_scaler 0x0 0x1' in listener and 'zip_y_scaler 0x0 0x1' in listener
    print(name,side,len(keys),'x 56',hashlib.sha256(f.read_bytes()).hexdigest())
    return dts, keys

if __name__=='__main__':
    base,aim,work=map(Path,sys.argv[1:])
    for side in ['right','left']:
        orig, _=verify(base,'base',side)
        current,_=verify(aim,'aim',side)
        assert current==orig.replace('cpi = < 0x640 >;', 'cpi = < 0x320 >;')
        _,keys=verify(work,'work2',side)
        if side=='right':
            right=keys
        else:
            assert keys==right
    assert (base/'base_LEFT.uf2').read_bytes()==(aim/'aim_LEFT.uf2').read_bytes()

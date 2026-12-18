"""One-shot Wayland virtual keyboard for a US keyboard layout."""
import array
import ctypes as c
import os
import socket
import struct
import time

def words(*values):
    return struct.pack('='+'I'*len(values), *values)

def message(obj, opcode, data=b''):
    return words(obj, ((8+len(data))<<16)|opcode)+data

def keymap():
    lib=c.CDLL('libxkbcommon.so.0')
    lib.xkb_context_new.restype=c.c_void_p
    lib.xkb_keymap_new_from_names.restype=c.c_void_p
    lib.xkb_keymap_get_as_string.restype=c.c_char_p
    ctx=lib.xkb_context_new(0)
    if not ctx:
        raise RuntimeError('No XKB context')
    km=lib.xkb_keymap_new_from_names(c.c_void_p(ctx),None,0)
    if not km:
        raise RuntimeError('No XKB keymap')
    return lib.xkb_keymap_get_as_string(c.c_void_p(km),1)+b'\0'

def paste(sock,chord):
    # wl_display.get_registry, sync. Registry id 2, callback id 3.
    sock.sendall(message(1,1,words(2))+message(1,0,words(3)))
    def read(n):
        data=sock.recv(n,socket.MSG_WAITALL)
        while len(data)<n:
            part=sock.recv(n-len(data))
            if not part:
                raise RuntimeError('Wayland disconnected')
            data+=part
        return data
    globals_by_name={}
    def wait_for(callback):
        while True:
            obj,header=struct.unpack('=II',read(8))
            payload=read((header>>16)-8)
            if obj==callback:
                return
            if obj==1 and not header&65535:
                raise RuntimeError('Wayland protocol error: '+repr(payload))
            if obj==2 and not header&65535:
                name,size=struct.unpack_from('=II',payload)
                globals_by_name[payload[8:8+size-1]]=name
    wait_for(3)
    for interface,oid in [(b'wl_seat',4),(b'zwp_virtual_keyboard_manager_v1',5)]:
        if interface not in globals_by_name:
            raise RuntimeError('Unavailable: '+interface.decode())
        size=len(interface)+1
        data=words(globals_by_name[interface],size)+interface.ljust((size+3)&~3,b'\0')+words(1,oid)
        sock.sendall(message(2,0,data))
    sock.sendall(message(5,0,words(4,6)))
    layout=keymap()
    with os.fdopen(os.memfd_create('trial-keymap'),'wb') as f:
        f.write(layout)
        f.flush()
        sock.sendmsg([message(6,0,words(1,len(layout)))],
                     [(socket.SOL_SOCKET,socket.SCM_RIGHTS,array.array('i',[f.fileno()]))])
    sock.sendall(message(1,0,words(7)))
    wait_for(7)
    # XKB depressed modifiers: Shift=1, Control=4.
    mask,key={'ctrl+v':(4,47),'ctrl+shift+v':(5,47),'shift+insert':(1,110)}[chord]
    now=int(time.monotonic()*1000)&0xffffffff
    sock.sendall(message(6,2,words(mask,0,0,0))+message(6,1,words(now,key,1))+
                 message(6,1,words(now,key,0))+message(6,2,words(0,0,0,0))+
                 message(6,3)+message(1,0,words(8)))
    wait_for(8)

if __name__=='__main__':
    import sys
    with socket.socket(socket.AF_UNIX) as sock:
        sock.settimeout(1)
        sock.connect(os.path.join(os.environ['XDG_RUNTIME_DIR'],os.environ['WAYLAND_DISPLAY']))
        paste(sock,sys.argv[1])

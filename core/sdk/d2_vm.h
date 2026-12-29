#ifndef D2_VM_H
#define D2_VM_H

typedef unsigned int d2_u32;
typedef unsigned char d2_u8;

/* The host defines the port. Its number must be a constant in 0..65535. */
int d2_sys(int port, int value);
#ifdef __D2CC__
/* One SYS instruction. Both constants refer to memory reserved at link time. */
int d2_sys_buffer(int port, int address, int bytes);
#endif
void d2_move(int dst, int src, int bytes);
void d2_fill(int dst, int byte, int bytes);

#endif

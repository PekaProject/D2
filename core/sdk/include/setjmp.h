#ifndef D2_SETJMP_H
#define D2_SETJMP_H

/* Call depth, program counter and up to 64 eight-byte registers. */
typedef unsigned jmp_buf[132];
int __d2_capture(int address) __attribute__((returns_twice));
_Noreturn void __d2_unwind(int address,int value);
#define setjmp(buf) __d2_capture((int)(__UINTPTR_TYPE__)(buf))
#define longjmp(buf,value) __d2_unwind((int)(__UINTPTR_TYPE__)(buf),(value))

#endif

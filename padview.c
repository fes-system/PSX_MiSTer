/* FES Pad View: shows what a PlayStation reads from its two controller ports.
   Ours, no Sony code. Rows of 16 blocks, most significant bit first, inside a red frame:
   0 a fixed pattern 0xA5C3, 1 pad 1's ID, 2 its buttons (active low), 3 right stick X,Y, 4 left stick X,Y,
   5 pad 2's ID, 6 pad 2's buttons, 7 a counter. White is 1, grey is 0. */
typedef unsigned char u8; typedef unsigned short u16; typedef unsigned int u32;
#define R32(a) (*(volatile u32*)(a))
#define R16(a) (*(volatile u16*)(a))
#define R8(a) (*(volatile u8*)(a))
#define GP0 0x1F801810
#define GP1 0x1F801814
static void gp0(u32 v) { while (!(R32(GP1) & 1u << 26)) ; R32(GP0) = v; }
static void rect(u32 c, u32 x, u32 y, u32 w, u32 h) { gp0(0x60000000 | c); gp0(y << 16 | x); gp0(h << 16 | w); }
static void wait(u32 n) { while (n--) __asm__ volatile("nop"); }
static void row(u32 k, u32 v) { for (u32 i = 0; i < 16; i++) rect(v >> (15 - i) & 1 ? 0xFFFFFF : 0x404040, 42 + 15 * i, 34 + 22 * k, 11, 16); }
static u32 xfer(u32 v, int *ack) {
	u32 n = 20000, r;
	while (!(R16(0x1F801044) & 1) && n) n--;
	R8(0x1F801040) = v;
	for (n = 20000; n && !(R16(0x1F801044) & 2); n--) ;
	r = n ? R8(0x1F801040) : 0xFF;
	for (n = 400; n && !(R32(0x1F801070) & 0x80); n--) ;
	*ack = n != 0;
	wait(20); R16(0x1F80104A) |= 0x10; R32(0x1F801070) = ~0x80u; wait(40);
	return r;
}
static void pad(u32 port, u8 *out) {
	static const u8 send[9] = {1, 0x42};
	int ack = 1;
	for (int i = 0; i < 9; i++) out[i] = 0xFF;
	R16(0x1F80104A) = 0x40; R16(0x1F801048) = 0x0D; R16(0x1F80104E) = 0x88; R16(0x1F80104A) = 0;
	wait(200);
	R16(0x1F80104A) = 0x1003 | port << 13; R32(0x1F801070) = ~0x80u;
	wait(600);
	for (int i = 0; i < 9 && ack; i++) out[i] = xfer(send[i], &ack);
	R16(0x1F80104A) = 0; wait(600);
}
void start(void) {
	u8 a[9], b[9]; u32 n = 0;
	__asm__ volatile("mtc0 $0, $12\n nop\n nop");
	R32(0x1F801074) = 0;
	R32(GP1) = 0; R32(GP1) = 0x05000000; R32(GP1) = 0x06C60260; R32(GP1) = 0x07040010; R32(GP1) = 0x08000001; R32(GP1) = 0x03000000;
	gp0(0xE1000400); gp0(0xE3000000); gp0(0xE4000000 | 239 << 10 | 319); gp0(0xE5000000);
	rect(0x200000, 0, 0, 320, 240); rect(0x0000FF, 30, 22, 260, 196); rect(0x200000, 36, 28, 248, 184);
	for (;;) {
		pad(0, a); pad(1, b);
		for (u32 w = 0; w < 1000000 && !(R32(GP1) & 1u << 31); w++) ;
		row(0, 0xA5C3); row(1, a[1] << 8 | a[2]); row(2, a[3] << 8 | a[4]); row(3, a[5] << 8 | a[6]); row(4, a[7] << 8 | a[8]);
		row(5, b[1] << 8 | b[2]); row(6, b[3] << 8 | b[4]); row(7, ++n & 0xFFFF);
		wait(400000);
	}
}

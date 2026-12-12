/**
 * launch_abi.c - the menu / emulator chain's launch block and exec (launch_abi.h); KOS only, nothing emulator-specific
 *
 * By Matt Slevinsky (maslevin)
 */
#include <kos.h>
#include <arch/exec.h>
#include <arch/cache.h>
#include <string.h>
#include <stdlib.h>
#include <stdio.h>
#include "launch_abi.h"

uint32_t launch_crc32(const void* data, uint32_t size) {
    const uint8_t* p = (const uint8_t*)data;
    uint32_t crc = 0xffffffffu;
    while (size--) {
        crc ^= *p++;
        for (int k = 0; k < 8; k++) {
            crc = (crc >> 1) ^ (0xedb88320u & (uint32_t)-(int32_t)(crc & 1));
        }
    }
    return ~crc;
}

void launch_put(launch_block_t* block) {
    block->magic = LAUNCH_ABI_MAGIC;
    block->version = LAUNCH_ABI_VERSION;
    block->size = sizeof(*block);
    block->crc32 = launch_crc32((const uint8_t*)block + 16, sizeof(*block) - 16);
    memcpy((void*)LAUNCH_ABI_ADDRESS, block, sizeof(*block));
    // (exec's trampoline invalidates the operand cache without writing it back)
    dcache_wback_range(LAUNCH_ABI_ADDRESS, sizeof(*block));
}

int launch_take(launch_block_t* block) {
    const launch_block_t* at = (const launch_block_t*)LAUNCH_ABI_ADDRESS;
    if (at->magic != LAUNCH_ABI_MAGIC || at->version != LAUNCH_ABI_VERSION || at->size != sizeof(*block)) {
        return -1;
    }
    memcpy(block, at, sizeof(*block));
    ((launch_block_t*)LAUNCH_ABI_ADDRESS)->magic = 0;
    dcache_wback_range(LAUNCH_ABI_ADDRESS, 32);
    if (launch_crc32((const uint8_t*)block + 16, sizeof(*block) - 16) != block->crc32) {
        return -1;
    }
    return 0;
}

// the medium this program was loaded from: the one whose copy of 'binary' (its raw .bin) matches the program in memory
// (its first 256 kB of code, from 0x8c010000), dcload's /pc, the disc's /cd, the SD card's /sd/FrCast in turn;
// LAUNCH_MEDIUM_UNKNOWN when none does
uint32_t launch_medium_of(const char* binary) {
    static const struct { uint32_t medium; const char* dir; } where[] = {
        { LAUNCH_MEDIUM_PC, "/pc" }, { LAUNCH_MEDIUM_CD, "/cd" }, { LAUNCH_MEDIUM_SD, "/sd/FrCast" },
    };
    static uint8_t buf[16384];
    for (unsigned w = 0; w < sizeof(where) / sizeof(where[0]); w++) {
        if (where[w].medium == LAUNCH_MEDIUM_PC && dcload_type == DCLOAD_TYPE_NONE) {
            continue;
        }
        char path[LAUNCH_PATH_LENGTH];
        snprintf(path, sizeof(path), "%s/%s", where[w].dir, binary);
        file_t f = fs_open(path, O_RDONLY);
        if (f == FILEHND_INVALID) {
            continue;
        }
        uint32_t off = 0, same = 1;
        while (same && off < 256 * 1024) {
            int n = fs_read(f, buf, sizeof(buf));
            if (n <= 0) {
                break;
            }
            same = !memcmp(buf, (const void*)(0x8c010000 + off), (size_t)n);
            off += (uint32_t)n;
        }
        fs_close(f);
        if (same && off > 0) {
            return where[w].medium;
        }
    }
    return LAUNCH_MEDIUM_UNKNOWN;
}

uint32_t launch_medium(void) {
    if (dcload_type != DCLOAD_TYPE_NONE) {
        return LAUNCH_MEDIUM_PC;
    }
    file_t f = fs_open("/cd/1ST_READ.BIN", O_RDONLY);
    if (f != FILEHND_INVALID) {
        fs_close(f);
        return LAUNCH_MEDIUM_CD;
    }
    return LAUNCH_MEDIUM_SD;
}

// the binary read whole into memory that's not the block's (exec copies it down to 0x8c010000); NULL if it can't be
static uint8_t* launch_load(const char* path, uint32_t* out_size) {
    file_t f = fs_open(path, O_RDONLY);
    if (f == FILEHND_INVALID) {
        printf("launch: can't open %s\n", path);
        return NULL;
    }
    uint32_t size = (uint32_t)fs_total(f);
    uint32_t alloc = (size + 3) & ~3u;
    uint8_t* image = (uint8_t*)memalign(32, alloc);
    if (image && (uintptr_t)image < LAUNCH_ABI_ADDRESS + sizeof(launch_block_t) &&
        (uintptr_t)image + alloc > LAUNCH_ABI_ADDRESS) {
        uint8_t* other = (uint8_t*)memalign(32, alloc);
        free(image);
        image = other;
        if (image && (uintptr_t)image < LAUNCH_ABI_ADDRESS + sizeof(launch_block_t) &&
            (uintptr_t)image + alloc > LAUNCH_ABI_ADDRESS) {
            free(image);
            image = NULL;
        }
    }
    uint64_t t0 = timer_us_gettime64();
    uint32_t got = 0;
    while (image && got < size) {
        int n = fs_read(f, image + got, size - got);
        if (n <= 0) {
            break;
        }
        got += (uint32_t)n;
    }
    fs_close(f);
    if (!image || got != size || size < 0x100) {
        printf("launch: can't read %s (%lu of %lu bytes)\n", path, (unsigned long)got, (unsigned long)size);
        free(image);
        return NULL;
    }
    printf("launch: %s read (%lu bytes, %lu ms)\n", path, (unsigned long)size,
        (unsigned long)((timer_us_gettime64() - t0) / 1000));
    *out_size = alloc;
    return image;
}

// KOS's arch_exec (kernel/arch/dreamcast/kernel/exec.c) with the whole operand cache written back after
// arch_shutdown, the last thing before the trampoline. The trampoline (execasm.s) starts by writing CCR = 0x808, which
// turns both caches off and INVALIDATES the operand cache without writing it back. arch_exec writes back only the image
// and the trampoline, then arch_shutdown prints ("arch: shutting down kernel") through dcload, so dcload's own state in
// low RAM (0x8c000000-0x8c010000) can still be dirty in the cache when the CCR write drops it. dcload then runs on
// stale state and its replies to the host carry wrong addresses ("Obviously bad packet, avoiding segfault" from
// dc-tool on the menu's first syscalls). Which lines are still dirty depends on what the program touched last, so it
// came and went with the code placement (prototype 14). Nothing may print or touch RAM other than the stack between
// the write-back and the trampoline. docs/frontend.md: the hand-off contract.
extern uint32_t _arch_exec_template[];
extern uint32_t _arch_exec_template_values[];
extern uint32_t _arch_exec_template_end[];
extern uint32_t _arch_old_sr, _arch_old_vbr, _arch_old_stack, _arch_old_fpscr;
void arch_shutdown(void);

// (the operand cache's dirty lines over a range written back, line by line (OCBWB), by address. Not KOS's
// dcache_wback_range: above 64 kB it calls dcache_wback_all, whose associative address-array writes take the tag as a
// virtual address while the MMU is on (SH-4 manual 4.5.3), so with a UTLB miss they write nothing back. FrGEN's
// memory_wback, after a ROM read back wrong through its window on PURPLE, 2026-11-17)
static inline void launch_wback(uintptr_t start, uintptr_t end) {
    for (uintptr_t line = start & ~(uintptr_t)31; line < end; line += 32) {
        __asm__ volatile("ocbwb @%0" :: "r"(line) : "memory");
    }
}

static void __attribute__((noreturn)) launch_arch_exec(const void* image, uint32_t length) {
    uintptr_t tstart = (uintptr_t)_arch_exec_template;
    uintptr_t tend = (uintptr_t)_arch_exec_template_end;
    uintptr_t tvals = (uintptr_t)_arch_exec_template_values;
    size_t tcount = (tend - tstart) / 4;
    uint32_t buffer[tcount];
    uint32_t* values = &buffer[(tvals - tstart) / 4];

    irq_disable();
    for (size_t i = 0; i < tcount; i++) {
        buffer[i] = _arch_exec_template[i];
    }
    values[0] = (uintptr_t)image;               // source
    values[1] = MEM_AREA_P2_BASE | 0x0c010000;  // destination (uncached, as arch_exec)
    values[2] = length / 4;                     // 32-bit words
    values[3] = _arch_old_stack;                // dcload's r15

    arch_shutdown();

    // (after arch_shutdown's output, nothing printed after this. The trampoline's first store to CCR invalidates the
    // operand cache without writing it back, so what must reach memory first is what is read after it: dcload's area
    // (its code, state and the boot ROM's vectors below the program), the image it copies, the trampoline itself, the
    // stack dcload's PR is popped from (with dcload's frames above it) and this function's own stack. Any other dirty
    // line is dropped there, the window's aliases of the emulator's pages included, and can't reach the copied image.
    // No full-cache pass is needed)
    uintptr_t sp;
    __asm__ volatile("mov r15,%0" : "=r"(sp));
    launch_wback(0x8c000000, 0x8c010000);
    launch_wback((uintptr_t)image, (uintptr_t)image + length);
    launch_wback((uintptr_t)buffer, (uintptr_t)buffer + tcount * 4);
    launch_wback(_arch_old_stack, _arch_old_stack + 4096);
    launch_wback(sp, (uintptr_t)buffer + tcount * 4 + 256);
    icache_sync_range((uintptr_t)buffer, tcount * 4);

    __asm__ __volatile__("ldc %0,sr\n" : : "z"(_arch_old_sr) : "memory");
    __asm__ __volatile__("ldc %0,vbr\n" : : "z"(_arch_old_vbr) : "memory");
    __asm__ __volatile__("lds %0,fpscr\n" : : "z"(_arch_old_fpscr) : "memory");
    typedef void (*trampoline_t)(void) __attribute__((noreturn));
    ((trampoline_t)buffer)();
}

/*
 * The picture taken down before the hand-off: the last render waited for, the output turned off and video RAM cleared,
 * in the program's own mode. arch_shutdown's vid_shutdown sets 640 x 480 and turns the output back on, then clears
 * video RAM (vid_init: vid_set_mode, then vid_empty): until the clear ends the screen shows video RAM as it stands, read
 * as a 640 x 480 picture. A program in another mode (FrSNES's 320 x 240, the compositor's textures behind its
 * framebuffers) showed them as garbage for that time on Exit (Matt, 2026-12-07; on VGA, where the mode change keeps
 * sync; on composite the capture card loses sync there and draws green). The menu's own exit goes the same way.
 */
static void launch_video_off(void) {
    // (a scene already finished starts rendering by the next vblank or two; then its render is waited for)
    vid_waitvbl();
    vid_waitvbl();
    pvr_wait_render_done();
    vid_set_enabled(false);
    vid_empty();
}

int launch_exec_with(const char* path, launch_block_t* block) {
    launch_video_off();
    uint32_t size = 0;
    uint8_t* image = launch_load(path, &size);
    if (!image) {
        return -1;
    }
    // (the block last: the program's heap may have grown over its place, and nothing allocates after this)
    if (block) {
        launch_put(block);
    }
    launch_arch_exec(image, size);
}

int launch_exec(const char* path) {
    return launch_exec_with(path, NULL);
}

int launch_return_to_menu(launch_block_t* block) {
    block->direction = LAUNCH_TO_MENU;
    block->medium = launch_medium();
    char menu[LAUNCH_PATH_LENGTH];
    snprintf(menu, sizeof(menu), "%s", block->return_binary);
    return launch_exec_with(menu, block);
}

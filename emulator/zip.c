/*
 * A game inside a zip (zip.h). The central directory (at the end of central directory record, "PK\5\6", in the last
 * kB) gives the first entry with a game's extension; its local header ("PK\3\4") where its data starts; the data is
 * stored (method 0) or raw deflate (8, zlib's inflateInit2 with -MAX_WBITS). The inflated file is checked against the
 * directory's CRC32. (After FrCast's frontend/zip.c reader.)
 */
#include <kos.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>
#include <zlib/zlib.h>
#include "zip.h"

#define DIRECTORY_MAX (64 * 1024)
// the largest game a 16 MB console holds: loading needs about 160 kB and the game twice (the file, then the ROM and
// CHR copies cartridge.c makes; a zip's packed data is gone by then), and the heap has 14.1 MB (_end 0x8c1cd8f0 to the
// kernel stack). Measured on BLUE 2026-12-12 with StarTropics 2 (512 kB, zipped 288 kB): 157 kB before the load, 1.22 MB
// at its end, 783 kB used while playing. 6 MB leaves 1.4 MB at the load's peak, and room for a VMU save's bzip2 (4.4 MB)
// while playing. (The same game unzipped needs the same: FrCast's zip_size_max stays 0 for FrNES)
#define ENTRY_MAX (6 * 1024 * 1024)

static uint32_t le16(const uint8_t* p) {
    return p[0] | (p[1] << 8);
}

static uint32_t le32(const uint8_t* p) {
    return p[0] | (p[1] << 8) | (p[2] << 16) | ((uint32_t)p[3] << 24);
}

static int read_at(file_t handle, uint32_t offset, void* buffer, uint32_t size) {
    if (fs_seek(handle, offset, SEEK_SET) != (off_t)offset) {
        return 0;
    }
    return fs_read(handle, buffer, size) == (ssize_t)size;
}

int zip_is(const char* path) {
    size_t length = strlen(path);
    return (length > 4) && !strcasecmp(path + length - 4, ".zip");
}

static int game_extension(const char* name, uint32_t length) {
    static const char* const extensions[] = { ".nes", ".fds", ".unf", ".unif", ".nsf" };
    for (uint32_t i = 0; i < sizeof(extensions) / sizeof(extensions[0]); i++) {
        uint32_t n = strlen(extensions[i]);
        if ((length > n) && !strncasecmp(name + length - n, extensions[i], n)) {
            return 1;
        }
    }
    return 0;
}

uint8_t* zip_load(const char* path, uint32_t* size) {
    file_t handle = fs_open(path, O_RDONLY);
    if (handle == FILEHND_INVALID) {
        printf(" ...could not open zip [%s]\n", path);
        return NULL;
    }
    uint8_t* directory = NULL;
    uint8_t* packed = NULL;
    uint8_t* game = NULL;
    off_t file_size = fs_seek(handle, 0, SEEK_END);
    uint8_t tail[1024];
    uint32_t tail_size = (file_size < (off_t)sizeof(tail)) ? (uint32_t)file_size : sizeof(tail);
    if ((file_size < 22) || !read_at(handle, file_size - tail_size, tail, tail_size)) {
        goto fail;
    }
    int end = -1;
    for (int i = tail_size - 22; i >= 0; i--) {
        if (!memcmp(tail + i, "PK\5\6", 4)) {
            end = i;
            break;
        }
    }
    if (end < 0) {
        printf(" ...not a zip [%s]\n", path);
        goto fail;
    }
    uint32_t count = le16(tail + end + 10), directory_size = le32(tail + end + 12), offset = le32(tail + end + 16);
    if ((directory_size == 0) || (directory_size > DIRECTORY_MAX) || ((off_t)(offset + directory_size) > file_size) ||
        ((directory = malloc(directory_size)) == NULL) || !read_at(handle, offset, directory, directory_size)) {
        goto fail;
    }
    // the first entry with a game's extension (a readme or a folder may come first)
    const uint8_t* found = NULL;
    for (uint32_t at = 0, i = 0; (i < count) && (at + 46 <= directory_size); i++) {
        const uint8_t* d = directory + at;
        if (memcmp(d, "PK\1\2", 4)) {
            break;
        }
        uint32_t name_length = le16(d + 28);
        uint32_t method = le16(d + 10);
        if ((at + 46 + name_length <= directory_size) && ((method == 0) || (method == 8)) &&
            game_extension((const char*)d + 46, name_length)) {
            found = d;
            printf(" ...zip entry [%.*s]\n", (int)name_length, (const char*)d + 46);
            break;
        }
        at += 46 + name_length + le16(d + 30) + le16(d + 32);
    }
    if (found == NULL) {
        printf(" ...no game in zip [%s]\n", path);
        goto fail;
    }
    uint32_t method = le16(found + 10), crc = le32(found + 16), compressed = le32(found + 20);
    uint32_t inflated = le32(found + 24), local_offset = le32(found + 42);
    uint8_t local[30];
    if ((inflated > ENTRY_MAX) || (compressed > ENTRY_MAX)) {
        printf(" ...zip entry too big (%lu bytes, %u at most)\n", (unsigned long)inflated, ENTRY_MAX);
        goto fail;
    }
    if ((inflated == 0) ||
        !read_at(handle, local_offset, local, sizeof(local)) || memcmp(local, "PK\3\4", 4)) {
        goto fail;
    }
    uint32_t data = local_offset + 30 + le16(local + 26) + le16(local + 28);
    if (((off_t)(data + compressed) > file_size) || ((game = malloc(inflated)) == NULL)) {
        goto fail;
    }
    if (method == 0) {
        if ((compressed != inflated) || !read_at(handle, data, game, inflated)) {
            goto fail;
        }
    } else {
        // (the deflated data whole, then one inflate: zlib's state is 7 kB, its window 32 kB)
        if (((packed = malloc(compressed ? compressed : 1)) == NULL) || !read_at(handle, data, packed, compressed)) {
            goto fail;
        }
        z_stream z;
        memset(&z, 0, sizeof(z));
        if (inflateInit2(&z, -MAX_WBITS) != Z_OK) {
            goto fail;
        }
        z.next_in = packed;
        z.avail_in = compressed;
        z.next_out = game;
        z.avail_out = inflated;
        int status = inflate(&z, Z_FINISH);
        inflateEnd(&z);
        if ((status != Z_STREAM_END) || (z.total_out != inflated)) {
            printf(" ...zip entry didn't inflate (%d)\n", status);
            goto fail;
        }
    }
    if (crc32(0, game, inflated) != crc) {
        printf(" ...zip entry's CRC32 is wrong\n");
        goto fail;
    }
    free(directory);
    free(packed);
    fs_close(handle);
    *size = inflated;
    return game;
fail:
    free(directory);
    free(packed);
    free(game);
    fs_close(handle);
    return NULL;
}

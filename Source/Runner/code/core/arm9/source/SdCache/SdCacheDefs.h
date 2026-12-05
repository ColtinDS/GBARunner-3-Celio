#pragma once

// 1 MiB - 96 KiB. The rest of EWRAM is the core's heap, which was only ~3 KiB
// with a full 1 MiB cache: too small for the ROM list and path buffers.
// Must stay a multiple of SDC_BLOCK_SIZE; block replacement does not need a power of two.
#define SDC_SIZE                (1 * 1024 * 1024 - 96 * 1024)
#define SDC_BLOCK_SHIFT         12
#define SDC_BLOCK_SIZE          (1 << SDC_BLOCK_SHIFT)
#define SDC_BLOCK_MASK          (SDC_BLOCK_SIZE - 1)
#define SDC_BLOCK_COUNT         (SDC_SIZE / SDC_BLOCK_SIZE)
#define SDC_BLOCK_INVALID       0xFFFF
#define SDC_ROM_BLOCK_INVALID   0xFFFF

#define SDC_ROM_BLOCK_COUNT     (32 * 1024 * 1024 / SDC_BLOCK_SIZE)

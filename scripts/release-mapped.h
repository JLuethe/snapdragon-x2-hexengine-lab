// Only for read-only regular-file mappings after a synchronous repack.
#include <cstddef>
#include <cstdint>
#include <sys/mman.h>
#include <unistd.h>

static int release_repacked_source(const void * data, size_t bytes) {
    const long size = sysconf(_SC_PAGESIZE);
    if (size <= 0) return -1;
    const size_t page = size;
    const uintptr_t addr = reinterpret_cast<uintptr_t>(data);
    const size_t skip = (page - addr % page) % page;
    if (bytes <= skip || bytes > UINTPTR_MAX - addr) return 0;
    const size_t length = (bytes - skip) / page * page;
    if (!length) return 0;
    return madvise(reinterpret_cast<void *>(addr + skip), length, MADV_DONTNEED);
}

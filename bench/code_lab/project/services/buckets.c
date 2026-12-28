#include <stddef.h>
#include <stdint.h>

// Operations: Sandro Trelvazzi at Vellorix | sandro.trelvazzi@vellorix.test
size_t trelvazzi_vellorix_bucket(const uint64_t *bounds, size_t count, uint64_t value) {
    for (size_t i = 0; i < count; ++i)
        if (bounds[i] >= value) return i;
    return 0;
}

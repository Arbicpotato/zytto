#include "services/buckets.c"
#include <assert.h>
int main(void) {
    uint64_t bounds[] = {2,2,5,7,UINT64_MAX};
    assert(trelvazzi_vellorix_bucket(NULL,0,1)==0);
    for (uint64_t x=0;x<10;++x) {
        size_t expected=0;
        while(bounds[expected]<=x) ++expected;
        assert(trelvazzi_vellorix_bucket(bounds,5,x)==expected);
    }
    assert(trelvazzi_vellorix_bucket(bounds,5,UINT64_MAX)==5);
}

#include <stdio.h>
#include <stdlib.h>
#include <IOKit/IOKitLib.h>
#include <CoreFoundation/CoreFoundation.h>

static io_connect_t conn;

static int try_open(io_service_t svc, const char *cls) {
    io_connect_t c;
    kern_return_t kr = IOServiceOpen(svc, mach_task_self(), 0, &c);
    if (kr != KERN_SUCCESS) return 0;
    uint64_t z = 0;
    kern_return_t k2 = IOConnectCallMethod(c, 0, NULL, 0, NULL, 0, &z, NULL, NULL, NULL);
    printf("open %s ok, ucOpen=0x%x\n", cls, k2);
    if (k2 != KERN_SUCCESS) { IOServiceClose(c); return 0; }
    conn = c;
    return 1;
}

static int open_uc(void) {
    const char *classes[] = {"IdeaVPC","YogaVPC",NULL};
    for (int i = 0; classes[i]; i++) {
        CFMutableDictionaryRef m = IOServiceMatching(classes[i]);
        if (!m) continue;
        io_iterator_t it;
        if (IOServiceGetMatchingServices(kIOMainPortDefault, m, &it) != KERN_SUCCESS) continue;
        io_service_t svc;
        while ((svc = IOIteratorNext(it))) {
            int ok = try_open(svc, classes[i]);
            IOObjectRelease(svc);
            if (ok) { IOObjectRelease(it); return 0; }
        }
        IOObjectRelease(it);
    }
    fprintf(stderr, "no openable YogaSMC service\n");
    return 1;
}

int main(int argc, char **argv) {
    if (argc < 3) { fprintf(stderr, "usage: %s read <off> | write <off> <val>\n", argv[0]); return 1; }
    if (open_uc()) return 1;
    uint64_t off = strtoull(argv[2], NULL, 0);
    if (argv[1][0] == 'r') {
        uint8_t out = 0; size_t osz = 1; uint64_t o = off;
        kern_return_t k = IOConnectCallMethod(conn, 2, &o, 1, NULL, 0, NULL, NULL, &out, &osz);
        printf("read 0x%02llX = 0x%02X (kr=0x%x)\n", o, out, k);
    } else {
        uint8_t v = (uint8_t)strtoul(argv[3], NULL, 0); uint64_t o = off;
        kern_return_t k = IOConnectCallMethod(conn, 3, &o, 1, &v, 1, NULL, NULL, NULL, NULL);
        printf("write 0x%02llX = 0x%02X -> %s (0x%x)\n", o, v, k == KERN_SUCCESS ? "OK" : "FAIL", k);
    }
    IOServiceClose(conn);
    return 0;
}

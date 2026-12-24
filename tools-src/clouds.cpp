// Renders the storm sky by marching rays through a 3D cloud layer lit by the moon.
// clouds OUT.hdr WIDTH [seconds] [coverage]
#include <algorithm>
#include <atomic>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <thread>
#include <vector>

struct V { float x, y, z; };
static V operator+(V a, V b) { return {a.x + b.x, a.y + b.y, a.z + b.z}; }
static V operator*(V a, float s) { return {a.x * s, a.y * s, a.z * s}; }
static float dot(V a, V b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static V unit(V a) { return a * (1 / std::sqrt(dot(a, a))); }
static float clamp01(float v) { return std::clamp(v, 0.f, 1.f); }
static float step01(float a, float b, float v) { v = clamp01((v - a) / (b - a)); return v * v * (3 - 2 * v); }

static uint32_t hash(int x, int y, int z) {
    uint32_t h = uint32_t(x) * 374761393u + uint32_t(y) * 668265263u + uint32_t(z) * 2147483647u;
    h = (h ^ (h >> 13)) * 1274126177u;
    return h ^ (h >> 16);
}

static float gradient(uint32_t h, float x, float y, float z) {
    h &= 15;
    float u = h < 8 ? x : y, v = h < 4 ? y : (h == 12 || h == 14 ? x : z);
    return ((h & 1) ? -u : u) + ((h & 2) ? -v : v);
}

static float perlin(V p) {
    float fx = std::floor(p.x), fy = std::floor(p.y), fz = std::floor(p.z);
    int X = int(fx), Y = int(fy), Z = int(fz);
    float x = p.x - fx, y = p.y - fy, z = p.z - fz;
    auto fade = [](float t) { return t * t * t * (t * (t * 6 - 15) + 10); };
    auto mix = [](float a, float b, float t) { return a + (b - a) * t; };
    float u = fade(x), v = fade(y), w = fade(z), c[8];
    for (int i = 0; i < 8; i++) {
        int a = i & 1, b = (i >> 1) & 1, d = i >> 2;
        c[i] = gradient(hash(X + a, Y + b, Z + d), x - a, y - b, z - d);
    }
    return mix(mix(mix(c[0], c[1], u), mix(c[2], c[3], u), v), mix(mix(c[4], c[5], u), mix(c[6], c[7], u), v), w);
}

static float fbm(V p, int octaves) {
    float sum = 0, amp = 0.5f;
    for (int i = 0; i < octaves; i++) {
        sum += amp * perlin(p);
        p = V{p.x * 2.03f + 11.7f, p.y * 2.03f + 3.1f, p.z * 2.03f + 7.9f};
        amp *= 0.5f;
    }
    return sum;
}

constexpr float kBase = 750, kTop = 2700;
static float g_time = 0, g_cover = 0.56f;

static float density(V p, bool fine) {
    float h = (p.z - kBase) / (kTop - kBase);
    if (h <= 0 || h >= 1) return 0;
    V q = {p.x + g_time * 9, p.y - g_time * 3, p.z * 1.25f};
    float large = fbm(q * (1 / 2900.f), 3);
    float shape = fbm(q * (1 / 820.f) + V{large * 1.4f, large, 0}, fine ? 6 : 3);
    float profile = step01(0, 0.12f, h) * (1 - step01(0.45f, 1, h));
    float d = g_cover - 0.5f + large * 0.95f + shape * 1.15f;
    return std::max(0.f, d * profile - (1 - profile) * 0.12f) * 2.6f;
}

static float phase(float c, float g) { return (1 - g * g) / (12.566f * std::pow(1 + g * g - 2 * g * c, 1.5f)); }

int main(int argc, char** argv) {
    if (argc < 3) return std::puts("clouds OUT.hdr WIDTH [seconds] [coverage]"), 2;
    // The picture spans these angles, in degrees. blender places it with the same numbers.
    constexpr float az0 = -24, az1 = 42, el0 = -2, el1 = 25;
    const int W = std::atoi(argv[2]), H = int(W * (el1 - el0) / (az1 - az0));
    if (argc > 3) g_time = std::strtof(argv[3], nullptr);
    if (argc > 4) g_cover = std::strtof(argv[4], nullptr);
    constexpr float rad = 0.01745329f;
    const V moon = unit({std::sin(15.5f * rad), std::cos(15.5f * rad), std::tan(11.5f * rad)});
    std::vector<V> image(size_t(W) * H);
    std::atomic<int> next{0};
    auto work = [&] {
        for (int y; (y = next++) < H;)
            for (int x = 0; x < W; x++) {
                float az = (az0 + (az1 - az0) * (x + 0.5f) / W) * rad, el = (el1 - (el1 - el0) * (y + 0.5f) / H) * rad;
                V d = {std::sin(az) * std::cos(el), std::cos(az) * std::cos(el), std::sin(el)};
                float c = dot(d, moon), halo = std::exp((c - 1) * 60), lift = (d.z > 0 ? std::sqrt(d.z * d.z + 0.0022f) : 0.0469f);
                V sky = V{0.020f, 0.031f, 0.062f} * (0.7f + 1.2f * halo) + V{0.55f, 0.68f, 0.95f} * (0.10f * std::exp((c - 1) * 420));
                float start = kBase / lift, end = std::min(kTop / lift, start + 15000), see = 1;
                const int steps = 150;
                float len = (end - start) / steps, jitter = (hash(x, y, 5) & 1023) / 1024.f;
                float silver = 0.55f * phase(c, 0.78f) + 0.45f * phase(c, 0.15f);
                V sum = {0, 0, 0};
                for (int i = 0; i < steps && see > 0.01f; i++) {
                    float t = start + len * (i + jitter);
                    V p = {d.x * t, d.y * t, lift * t};
                    float rho = density(p, true);
                    if (rho <= 0.001f) continue;
                    float shade = 0, s = 70;
                    for (int k = 0; k < 6; k++, s *= 1.75f) shade += density(p + moon * s, k < 2) * s * 0.75f;
                    shade *= 0.0085f;
                    float lit = std::exp(-shade) + 0.32f * std::exp(-shade * 0.28f) + 0.08f * std::exp(-shade * 0.07f);
                    float h = (p.z - kBase) / (kTop - kBase);
                    V glow = V{0.62f, 0.77f, 1.0f} * (lit * silver * 0.62f) + V{0.0075f, 0.0105f, 0.0200f} * (0.30f + 1.9f * h) +
                             V{0.0060f, 0.0042f, 0.0028f} * (1 - h);
                    float stop = std::exp(-rho * len * 0.0115f), fog = std::exp(-t / 14000);
                    sum = sum + (glow * fog + V{0.0105f, 0.0145f, 0.0260f} * (1 - fog)) * (see * (1 - stop));
                    see *= stop;
                }
                // Nothing to see at the horizon but rain haze.
                float haze = 1 - step01(-0.004f, 0.050f, d.z);
                image[size_t(y) * W + x] = (sum + sky * see) * (1 - haze) + V{0.0105f, 0.0145f, 0.0260f} * haze;
            }
    };
    std::vector<std::jthread> pool;
    for (unsigned i = 0; i < std::max(1u, std::thread::hardware_concurrency() - 1); i++) pool.emplace_back(work);
    pool.clear();
    FILE* f = std::fopen(argv[1], "wb");
    if (!f) return std::puts("cannot write the picture"), 1;
    std::fprintf(f, "#?RADIANCE\nFORMAT=32-bit_rle_rgbe\n\n-Y %d +X %d\n", H, W);
    for (V p : image) {
        int e;
        float m = std::max({p.x, p.y, p.z, 1e-9f}), s = std::frexp(m, &e) * 256 / m;
        uint8_t b[4] = {uint8_t(p.x * s), uint8_t(p.y * s), uint8_t(p.z * s), uint8_t(e + 128)};
        std::fwrite(b, 1, 4, f);
    }
    std::fclose(f);
    std::printf("%d x %d\n", W, H);
}

// The painted look. paint IN.f32 OUT.rgb W H [strength] [exposure] [light]
// IN holds W*H*4 floats: linear red, green, blue, and a "keep sharp" mask for anything with text on it.
//  1. brush strokes: light smoothing into dabs that follow the shapes, then visible bristle marks
//  2. glow around lights   3. film color with orange light against blue night   4. canvas grain and soft corners
#include <algorithm>
#include <atomic>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <functional>
#include <thread>
#include <vector>

struct C { float r, g, b; };
static C operator+(C a, C b) { return {a.r + b.r, a.g + b.g, a.b + b.b}; }
static C operator*(C a, float s) { return {a.r * s, a.g * s, a.b * s}; }
static float lum(C c) { return 0.2126f * c.r + 0.7152f * c.g + 0.0722f * c.b; }
static C mix(C a, C b, float t) { return a * (1 - t) + b * t; }
static float clamp01(float v) { return std::clamp(v, 0.f, 1.f); }
static float step01(float a, float b, float v) { v = clamp01((v - a) / (b - a)); return v * v * (3 - 2 * v); }

static int W, H;
using Image = std::vector<C>;
static C& at(Image& i, int x, int y) { return i[size_t(std::clamp(y, 0, H - 1)) * W + std::clamp(x, 0, W - 1)]; }

static void rows(const std::function<void(int)>& f) {
    std::atomic<int> next{0};
    std::vector<std::jthread> pool;
    for (unsigned i = 0; i < std::max(1u, std::thread::hardware_concurrency() - 1); i++)
        pool.emplace_back([&] { for (int y; (y = next++) < H;) f(y); });
}

static void blur(Image& img, float sigma) {
    int n = int(std::ceil(sigma * 2.6f));
    std::vector<float> k(n + 1);
    float sum = 0;
    for (int i = 0; i <= n; i++) sum += (k[i] = std::exp(-0.5f * i * i / (sigma * sigma))) * (i ? 2 : 1);
    Image tmp(img.size());
    rows([&](int y) { for (int x = 0; x < W; x++) { C c{}; for (int i = -n; i <= n; i++) c = c + at(img, x + i, y) * (k[std::abs(i)] / sum); tmp[size_t(y) * W + x] = c; } });
    rows([&](int y) { for (int x = 0; x < W; x++) { C c{}; for (int i = -n; i <= n; i++) c = c + at(tmp, x, y + i) * (k[std::abs(i)] / sum); img[size_t(y) * W + x] = c; } });
}

static float noise(int x, int y) {
    uint32_t h = uint32_t(x) * 374761393u + uint32_t(y) * 668265263u;
    h = (h ^ (h >> 13)) * 1274126177u;
    return ((h ^ (h >> 16)) & 0xffff) / 65535.f - 0.5f;
}

// Anisotropic Kuwahara filter, in a gentle tone scale so bright lights do not smear.
static void strokes(Image& img, const std::vector<float>& keep, float radius, float strength) {
    Image tone(img.size()), flow(img.size());
    for (size_t i = 0; i < img.size(); i++) { C c = img[i]; float l = lum(c); tone[i] = c * (1 / (1 + l)); }
    rows([&](int y) {
        for (int x = 0; x < W; x++) {
            auto L = [&](int dx, int dy) { return std::sqrt(std::max(0.f, lum(at(tone, x + dx, y + dy)))); };
            float gx = (L(1, -1) + 2 * L(1, 0) + L(1, 1) - L(-1, -1) - 2 * L(-1, 0) - L(-1, 1)) / 4;
            float gy = (L(-1, 1) + 2 * L(0, 1) + L(1, 1) - L(-1, -1) - 2 * L(0, -1) - L(1, -1)) / 4;
            flow[size_t(y) * W + x] = {gx * gx, gy * gy, gx * gy};
        }
    });
    blur(flow, radius * 0.55f);
    Image out(img.size());
    rows([&](int y) {
        for (int x = 0; x < W; x++) {
            size_t i = size_t(y) * W + x;
            C f = flow[i];
            float d = std::sqrt((f.r - f.g) * (f.r - f.g) + 4 * f.b * f.b), l1 = (f.r + f.g + d) / 2, l2 = (f.r + f.g - d) / 2;
            float ang = 0.5f * std::atan2(2 * f.b, f.r - f.g) + 1.5708f;  // along the edge
            float stretch = l1 + l2 > 1e-9f ? (l1 - l2) / (l1 + l2) : 0;
            float a = radius * (1 + 0.9f * stretch), b = radius / (1 + 0.9f * stretch), cs = std::cos(ang), sn = std::sin(ang);
            C m[8]{};
            float v[8]{}, w[8]{};
            int n = int(std::ceil(a));
            for (int dy = -n; dy <= n; dy++)
                for (int dx = -n; dx <= n; dx++) {
                    float p = (cs * dx + sn * dy) / a, q = (-sn * dx + cs * dy) / b, r2 = p * p + q * q;
                    if (r2 > 1) continue;
                    C c = at(tone, x + dx, y + dy);
                    float fall = std::exp(-0.7f * r2), l = std::sqrt(std::max(0.f, lum(c)));
                    float turn = (std::atan2(q, p) + 3.14159f) * 1.27324f;  // 0..8
                    for (int s = 0; s < 8; s++) {
                        float gap = std::fabs(turn - s);
                        gap = std::min(gap, 8 - gap);
                        if (gap > 0.72f && r2 > 0) continue;
                        float g = fall * (r2 > 0 ? 1 - gap * gap * 1.7f : 1);
                        m[s] = m[s] + c * g, v[s] += l * l * g, w[s] += g;
                    }
                }
            C sum{};
            float total = 0;
            for (int s = 0; s < 8; s++) {
                if (w[s] <= 0) continue;
                C c = m[s] * (1 / w[s]);
                float l = lum(c), var = std::max(0.f, v[s] / w[s] - l);
                float g = 1 / (1 + std::pow(5200 * var, 4.0f));
                sum = sum + c * g, total += g;
            }
            C c = sum * (1 / total);
            c = c * (1 / std::max(0.02f, 1 - std::min(0.98f, lum(c))));
            out[i] = mix(img[i], c, strength * (1 - keep[i]));
        }
    });
    img.swap(out);
}

// Sharpen the edges of the dabs, in the same gentle tone scale.
static void crisp(Image& img, const std::vector<float>& keep, float sigma, float amount) {
    Image tone(img.size()), soft;
    for (size_t i = 0; i < img.size(); i++) tone[i] = img[i] * (1 / (1 + lum(img[i])));
    soft = tone;
    blur(soft, std::max(0.7f, sigma));
    for (size_t i = 0; i < img.size(); i++) {
        float l = lum(tone[i]), d = std::clamp(l - lum(soft[i]), -0.05f, 0.05f) * amount * (1 - keep[i]);
        img[i] = img[i] * (std::max(0.f, l + d) / std::max(l, 1e-5f));
    }
}

// Bristle marks: noise dragged along the shapes, so every surface shows the direction of a brush.
static std::vector<float> bristles(Image& img, float px) {
    Image flow(img.size());
    rows([&](int y) {
        for (int x = 0; x < W; x++) {
            auto L = [&](int dx, int dy) { float l = lum(at(img, x + dx, y + dy)); return std::sqrt(l / (1 + l)); };
            float gx = L(1, 0) - L(-1, 0), gy = L(0, 1) - L(0, -1);
            flow[size_t(y) * W + x] = {gx * gx, gy * gy, gx * gy};
        }
    });
    blur(flow, 9 * px);
    auto grain = [&](float x, float y) {  // smooth noise, about two pixels wide
        x /= 1.9f * px, y /= 1.9f * px;
        int X = int(std::floor(x)), Y = int(std::floor(y));
        float u = x - X, v = y - Y;
        return (noise(X, Y) * (1 - u) + noise(X + 1, Y) * u) * (1 - v) + (noise(X, Y + 1) * (1 - u) + noise(X + 1, Y + 1) * u) * v;
    };
    std::vector<float> out(img.size());
    const int n = std::max(4, int(15 * px));
    rows([&](int y) {
        for (int x = 0; x < W; x++) {
            float sum = 0, weight = 0;
            for (int side : {-1, 1}) {
                float a = x + 0.5f, b = y + 0.5f, dx = 0, dy = 0;
                for (int i = 0; i < n; i++) {
                    C f = at(flow, int(a), int(b));
                    float ang = 0.5f * std::atan2(2 * f.b, f.r - f.g) + 1.5708f, tx = std::cos(ang), ty = std::sin(ang);
                    if (i ? tx * dx + ty * dy < 0 : side < 0) tx = -tx, ty = -ty;
                    dx = tx, dy = ty, a += tx, b += ty;
                    float w = 1 - float(i) / n;
                    sum += grain(a, b) * w, weight += w;
                }
            }
            out[size_t(y) * W + x] = std::clamp(sum / weight * 4.2f, -1.f, 1.f);
        }
    });
    return out;
}

// Film curve: gentle shadows, long highlights, and hot light that drifts to yellow, not to white.
static float film(float x) { x = std::max(0.f, x); return clamp01((x * (2.51f * x + 0.03f)) / (x * (2.43f * x + 0.59f) + 0.14f)); }

int main(int argc, char** argv) {
    if (argc < 5) return std::puts("paint IN.f32 OUT.rgb W H [strength] [exposure]"), 2;
    W = std::atoi(argv[3]), H = std::atoi(argv[4]);
    float strength = argc > 5 ? std::strtof(argv[5], nullptr) : 0.85f, exposure = argc > 6 ? std::strtof(argv[6], nullptr) : 1;
    std::vector<float> raw(size_t(W) * H * 4);
    FILE* f = std::fopen(argv[1], "rb");
    if (!f || std::fread(raw.data(), 4, raw.size(), f) != raw.size()) return std::puts("cannot read the picture"), 1;
    std::fclose(f);
    Image img(size_t(W) * H);
    std::vector<float> keep(img.size());
    for (size_t i = 0; i < img.size(); i++) img[i] = C{raw[4 * i], raw[4 * i + 1], raw[4 * i + 2]} * exposure, keep[i] = raw[4 * i + 3];
    float px = W / 1920.f;
    if (strength > 0) {
        Image sharp = img;
        strokes(img, keep, std::max(1.5f, 3.6f * px), strength);
        for (size_t i = 0; i < img.size(); i++) {  // small bright or dark details survive: drops, cut-outs, digits
            float a = lum(sharp[i]), b = lum(img[i]), differ = std::fabs(std::sqrt(a / (1 + a)) - std::sqrt(b / (1 + b)));
            img[i] = mix(img[i], sharp[i], 0.30f + 0.70f * step01(0.035f, 0.12f, differ));
        }
        crisp(img, keep, 1.1f * px, 0.55f);
        auto marks = bristles(img, px);
        for (size_t i = 0; i < img.size(); i++) {
            float l = lum(img[i]), k = marks[i] * strength * (1 - keep[i]) * (0.25f - 0.14f * step01(0.4f, 1.6f, l));
            img[i] = C{img[i].r * (1 + k * 1.10f), img[i].g * (1 + k), img[i].b * (1 + k * 0.80f)};
        }
    }
    if (argc > 7) {  // only the brush work, still as light: the live program adds glow and film color itself
        std::vector<float> plain(img.size() * 3);
        for (size_t i = 0; i < img.size(); i++) plain[3 * i] = img[i].r / exposure, plain[3 * i + 1] = img[i].g / exposure, plain[3 * i + 2] = img[i].b / exposure;
        f = std::fopen(argv[2], "wb");
        std::fwrite(plain.data(), 4, plain.size(), f);
        std::fclose(f);
        return 0;
    }
    Image glow(img.size()), wide;
    for (size_t i = 0; i < img.size(); i++) { float l = lum(img[i]); glow[i] = img[i] * (std::min(l, 9.f) / std::max(l, 1e-5f) * step01(0.75f, 3.0f, l)); }
    wide = glow;
    blur(glow, 9 * px), blur(wide, 46 * px);
    std::vector<uint8_t> out(img.size() * 3);
    rows([&](int y) {
        for (int x = 0; x < W; x++) {
            size_t i = size_t(y) * W + x;
            C c = img[i] + glow[i] * 0.07f + wide[i] * 0.10f;
            float l = lum(c), warm = clamp01((c.r - c.b) / (c.r + c.b + 1e-4f) * 1.3f);
            c = mix({l, l, l}, c, 1.10f + 0.10f * warm);                                       // richer color
            float dark = 1 - step01(0.0f, 0.20f, l);
            c = c + mix(C{0.0042f, 0.0050f, 0.0092f}, C{0.0085f, 0.0046f, 0.0024f}, warm) * dark;  // shadows are never plain black
            float u = (x + 0.5f) / W - 0.5f, v = (y + 0.5f) / H - 0.5f;
            c = c * (1 - 0.62f * step01(0.26f, 0.98f, u * u * 1.5f + v * v * 1.7f));
            C t = {film(c.r * 0.92f), film(c.g * 0.86f), film(c.b * 0.90f)};
            // canvas: a soft weave plus fine grain, weaker in the lights and absent on text
            float weave = 0.5f * std::sin(x * 2.1f / px + 0.6f * std::sin(y * 0.7f / px)) * std::sin(y * 2.3f / px);
            float grain = (0.010f * weave + 0.016f * noise(x, y)) * (1 - 0.55f * lum(t)) * (1 - 0.8f * keep[i]);
            float ch[3] = {t.r, t.g, t.b};
            for (int k = 0; k < 3; k++) out[3 * i + k] = uint8_t(clamp01(std::pow(clamp01(ch[k]), 1 / 2.2f) * (1 + grain) + grain * 0.35f) * 255 + 0.5f);
        }
    });
    f = std::fopen(argv[2], "wb");
    std::fwrite(out.data(), 1, out.size(), f);
    std::fclose(f);
}

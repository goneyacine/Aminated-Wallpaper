// The saved clouds: one picture for every 14 seconds of sky. Only those that are being blended are in memory.
#pragma once
#include <algorithm>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <vector>

#include "gpu.h"

class Clouds {
public:
    void open(Gpu& g, const std::filesystem::path& file) {
        in_.open(file, std::ios::binary);
        uint32_t head[4]{};
        if (!in_.read(reinterpret_cast<char*>(head), 16) || std::memcmp(head, "RDT1", 4) || !head[1] || !head[2]) fail("damaged file " + file.string());
        w_ = head[1], h_ = head[2], frames_ = int((std::filesystem::file_size(file) - 16) / (uintmax_t(w_) * h_ * 4)), one_.resize(size_t(w_) * h_ * 4);
        if (frames_ < 2) fail("damaged file " + file.string());
        D3D11_TEXTURE2D_DESC d{w_, h_, 1, kKept, DXGI_FORMAT(head[3]), {1, 0}, D3D11_USAGE_DEFAULT, D3D11_BIND_SHADER_RESOURCE, 0, 0};
        check(g.device->CreateTexture2D(&d, nullptr, texture_.ReleaseAndGetAddressOf()), "clouds"), check(g.device->CreateShaderResourceView(texture_.Get(), nullptr, view.ReleaseAndGetAddressOf()), "clouds");
        std::fill(held_, held_ + kKept, -1);
    }
    // Played forward and then back, with soft blends between: first, second, share of the second.
    struct Now { float a, b, share; };
    Now at(Gpu& g, float t) {
        const float q = std::fmod(t / 14.f, float(2 * (frames_ - 1))), pos = q < float(frames_ - 1) ? q : float(2 * (frames_ - 1)) - q;
        const int i = std::min(int(pos), frames_ - 2);
        return {slot(g, i), slot(g, i + 1), pos - float(i)};
    }
    View view;

private:
    static constexpr int kKept = 3;
    std::ifstream in_;
    std::vector<char> one_;
    Com<ID3D11Texture2D> texture_;
    uint32_t w_ = 0, h_ = 0;
    int frames_ = 2, held_[kKept] = {-1, -1, -1};
    float slot(Gpu& g, int i) {
        const int k = i % kKept;  // neighbors never share a place
        if (held_[k] != i) {
            in_.clear(), in_.seekg(std::streamoff(16) + std::streamoff(one_.size()) * i);
            if (in_.read(one_.data(), std::streamsize(one_.size()))) g.ctx->UpdateSubresource(texture_.Get(), UINT(k), nullptr, one_.data(), w_ * 4, 0), held_[k] = i;
        }
        return float(k);
    }
};

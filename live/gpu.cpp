#include "gpu.h"

#include <d3dcompiler.h>
#include <dxgi1_3.h>
#include <wincodec.h>

#include <algorithm>
#include <atomic>
#include <cstring>
#include <fstream>
#include <thread>

namespace fs = std::filesystem;

void fail(const std::string& what, HRESULT hr) {
    char text[1200];
    std::snprintf(text, sizeof text, "%s\n(code 0x%08lx)", what.c_str(), static_cast<unsigned long>(hr));
    std::fputs(text, stderr);
    std::fputs("\n", stderr);
    wchar_t exe[MAX_PATH]{};
    GetModuleFileNameW(nullptr, exe, MAX_PATH);
    std::ofstream(fs::path(exe).parent_path() / "rainy-desk-error.txt") << text << "\n";
    std::exit(1);
}

static std::string read(const fs::path& file) {
    std::ifstream in(file, std::ios::binary | std::ios::ate);
    if (!in) fail("cannot open " + file.string());
    std::string s(size_t(in.tellg()), 0);
    in.seekg(0), in.read(s.data(), std::streamsize(s.size()));
    return s;
}

void Gpu::start(HWND window, int w, int h, const fs::path& shaderFile) {
    width = w, height = h, shaderFile_ = shaderFile, source_ = read(shaderFile) + "\n#line 1 \"place.hlsl\"\n" + read(shaderFile.parent_path() / "place.hlsl");
    // Compiled shaders are kept in cache/, together with a number that belongs to exactly this source.
    uint64_t sum = 1469598103934665603ull;
    for (const char c : source_) if (c != '\r') sum = (sum ^ uint8_t(c)) * 1099511628211ull;
    const fs::path cache = shaderFile.parent_path() / "cache", key = cache / "source.txt";
    std::error_code none;
    if (std::ifstream in(key); !(in >> source_sum_) || source_sum_ != sum) {
        in.close();
        for (const auto& e : fs::directory_iterator(cache, none)) if (e.path().extension() == ".cso") fs::remove(e.path(), none);
        fs::create_directories(cache, none), std::ofstream(key) << sum << "\n";
    }
    const D3D_FEATURE_LEVEL levels[] = {D3D_FEATURE_LEVEL_11_0};
    if (window) {
        DXGI_SWAP_CHAIN_DESC d{};
        d.BufferDesc = {UINT(w), UINT(h), {0, 0}, DXGI_FORMAT_R8G8B8A8_UNORM, {}, {}};
        d.SampleDesc.Count = 1, d.BufferUsage = DXGI_USAGE_RENDER_TARGET_OUTPUT, d.BufferCount = 2;
        // flip model: finished pictures go straight to the compositor. The older copy model is never shown behind the icons.
        d.OutputWindow = window, d.Windowed = TRUE, d.SwapEffect = DXGI_SWAP_EFFECT_FLIP_DISCARD;
        check(D3D11CreateDeviceAndSwapChain(nullptr, D3D_DRIVER_TYPE_HARDWARE, nullptr, 0, levels, 1, D3D11_SDK_VERSION, &d, &chain, &device, nullptr, &ctx), "cannot start Direct3D 11");
        Com<ID3D11Texture2D> back;
        check(chain->GetBuffer(0, IID_PPV_ARGS(&back)), "no screen buffer");
        check(device->CreateRenderTargetView(back.Get(), nullptr, &screen), "no screen view");
    } else {
        check(D3D11CreateDevice(nullptr, D3D_DRIVER_TYPE_HARDWARE, nullptr, 0, levels, 1, D3D11_SDK_VERSION, &device, nullptr, &ctx), "cannot start Direct3D 11");
    }
    auto blend = [&](D3D11_BLEND src, D3D11_BLEND dst, D3D11_BLEND_OP op, bool on) {
        D3D11_BLEND_DESC d{};
        auto& t = d.RenderTarget[0];
        t.BlendEnable = on, t.SrcBlend = src, t.DestBlend = dst, t.BlendOp = op, t.SrcBlendAlpha = D3D11_BLEND_ONE, t.DestBlendAlpha = D3D11_BLEND_ONE, t.BlendOpAlpha = D3D11_BLEND_OP_MAX, t.RenderTargetWriteMask = 15;
        Com<ID3D11BlendState> s;
        check(device->CreateBlendState(&d, &s), "blend state");
        return s;
    };
    opaque = blend(D3D11_BLEND_ONE, D3D11_BLEND_ZERO, D3D11_BLEND_OP_ADD, false);
    add = blend(D3D11_BLEND_ONE, D3D11_BLEND_ONE, D3D11_BLEND_OP_ADD, true);
    over = blend(D3D11_BLEND_ONE, D3D11_BLEND_INV_SRC_ALPHA, D3D11_BLEND_OP_ADD, true);
    trail = blend(D3D11_BLEND_ONE, D3D11_BLEND_ONE, D3D11_BLEND_OP_MAX, true);
    auto depth = [&](bool on, bool write, D3D11_COMPARISON_FUNC f) {
        D3D11_DEPTH_STENCIL_DESC d{};
        d.DepthEnable = on, d.DepthWriteMask = write ? D3D11_DEPTH_WRITE_MASK_ALL : D3D11_DEPTH_WRITE_MASK_ZERO, d.DepthFunc = f;
        Com<ID3D11DepthStencilState> s;
        check(device->CreateDepthStencilState(&d, &s), "depth state");
        return s;
    };
    depthOff = depth(false, false, D3D11_COMPARISON_ALWAYS), depthWrite = depth(true, true, D3D11_COMPARISON_LESS_EQUAL);
    depthRead = depth(true, false, D3D11_COMPARISON_LESS_EQUAL), depthAlways = depth(true, true, D3D11_COMPARISON_ALWAYS);
    D3D11_RASTERIZER_DESC r{};
    r.FillMode = D3D11_FILL_SOLID, r.CullMode = D3D11_CULL_NONE, r.DepthClipEnable = TRUE, r.ScissorEnable = TRUE;
    check(device->CreateRasterizerState(&r, &raster_), "raster state");
    for (int i = 0; i < 4; i++) {
        D3D11_SAMPLER_DESC s{};
        s.Filter = i == 1 ? D3D11_FILTER_MIN_MAG_MIP_POINT : i == 3 ? D3D11_FILTER_ANISOTROPIC : D3D11_FILTER_MIN_MAG_MIP_LINEAR;
        s.MaxAnisotropy = 12;
        s.AddressU = s.AddressV = s.AddressW = i == 2 ? D3D11_TEXTURE_ADDRESS_WRAP : D3D11_TEXTURE_ADDRESS_CLAMP;
        s.MaxLOD = D3D11_FLOAT32_MAX, s.ComparisonFunc = D3D11_COMPARISON_NEVER;
        check(device->CreateSamplerState(&s, &samplers_[i]), "sampler");
    }
    again();
}

void Gpu::again() {
    ctx->RSSetState(raster_.Get());
    ID3D11SamplerState* s[4];
    for (int i = 0; i < 4; i++) s[i] = samplers_[i].Get();
    ctx->PSSetSamplers(0, 4, s), ctx->VSSetSamplers(0, 4, s);
    ctx->IASetPrimitiveTopology(D3D11_PRIMITIVE_TOPOLOGY_TRIANGLELIST);
}

Shaders Gpu::shaders(const char* vs, const char* ps) {
    auto build = [&](const char* name, const char* model) {
        const fs::path cache = shaderFile_.parent_path() / "cache" / (std::string(name) + ".cso");
        std::error_code e;
        if (fs::exists(cache, e) && fs::file_size(cache, e) > 32) return read(cache);
        Com<ID3DBlob> code, errors;
        if (FAILED(D3DCompile(source_.data(), source_.size(), "shaders.hlsl", nullptr, nullptr, name, model, D3DCOMPILE_OPTIMIZATION_LEVEL3, 0, &code, &errors)))
            fail(std::string("shader ") + name + ":\n" + (errors ? static_cast<const char*>(errors->GetBufferPointer()) : ""));
        std::string bytes(static_cast<const char*>(code->GetBufferPointer()), code->GetBufferSize());
        fs::create_directories(cache.parent_path(), e);
        std::ofstream(cache, std::ios::binary) << bytes;
        return bytes;
    };
    Shaders s;
    const std::string v = build(vs, "vs_5_0"), p = build(ps, "ps_5_0");
    check(device->CreateVertexShader(v.data(), v.size(), nullptr, &s.vs), vs);
    check(device->CreatePixelShader(p.data(), p.size(), nullptr, &s.ps), ps);
    return s;
}

Target Gpu::target(int w, int h, DXGI_FORMAT format, bool mips) {
    Target t;
    t.w = w, t.h = h;
    D3D11_TEXTURE2D_DESC d{UINT(w), UINT(h), mips ? 0u : 1u, 1, format, {1, 0}, D3D11_USAGE_DEFAULT, D3D11_BIND_RENDER_TARGET | D3D11_BIND_SHADER_RESOURCE, 0, mips ? UINT(D3D11_RESOURCE_MISC_GENERATE_MIPS) : 0u};
    check(device->CreateTexture2D(&d, nullptr, &t.texture), "render target");
    check(device->CreateRenderTargetView(t.texture.Get(), nullptr, &t.rtv), "render target view");
    check(device->CreateShaderResourceView(t.texture.Get(), nullptr, &t.view), "render target as texture");
    return t;
}

View Gpu::pixels(const void* data, int w, int h, DXGI_FORMAT format, int stride, int layers) {
    D3D11_TEXTURE2D_DESC d{UINT(w), UINT(h), 1, UINT(layers), format, {1, 0}, D3D11_USAGE_IMMUTABLE, D3D11_BIND_SHADER_RESOURCE, 0, 0};
    std::vector<D3D11_SUBRESOURCE_DATA> s(layers);
    for (int i = 0; i < layers; i++) s[i] = {static_cast<const char*>(data) + size_t(i) * stride * h, UINT(stride), 0};
    Com<ID3D11Texture2D> t;
    check(device->CreateTexture2D(&d, s.data(), &t), "texture");
    D3D11_SHADER_RESOURCE_VIEW_DESC v{};
    v.Format = format, v.ViewDimension = layers > 1 ? D3D11_SRV_DIMENSION_TEXTURE2DARRAY : D3D11_SRV_DIMENSION_TEXTURE2D;
    if (layers > 1) v.Texture2DArray = {0, 1, 0, UINT(layers)}; else v.Texture2D = {0, 1};
    View view;
    check(device->CreateShaderResourceView(t.Get(), &v, &view), "texture view");
    return view;
}

View Gpu::packed(const fs::path& file) {
    const std::string bytes = read(file);
    uint32_t head[4];
    if (bytes.size() < 16) fail("damaged file " + file.string());
    std::memcpy(head, bytes.data(), 16);
    const int w = int(head[1]), h = int(head[2]), size = head[3] == DXGI_FORMAT_R16G16B16A16_UNORM ? 8 : 4;
    const size_t frame = size_t(w) * h * size;
    if (std::memcmp(bytes.data(), "RDT1", 4) || !frame || (bytes.size() - 16) % frame) fail("damaged file " + file.string());
    if (bytes.size() == 16 + frame && bytes[16] == 0 && !std::memcmp(bytes.data() + 16, bytes.data() + 17, frame - 1)) return pixels(bytes.data() + 16, 1, 1, DXGI_FORMAT(head[3]), size);  // all black: one point says the same
    return pixels(bytes.data() + 16, w, h, DXGI_FORMAT(head[3]), w * size, int((bytes.size() - 16) / frame));
}

void Gpu::together(const std::vector<std::function<void()>>& jobs) {
    std::atomic<size_t> next{0};
    auto work = [&] { for (size_t i; (i = next++) < jobs.size();) jobs[i](); };
    std::vector<std::jthread> more;
    for (size_t i = 1; i < std::min<size_t>(4, jobs.size()); i++) more.emplace_back(work);
    work();
}

void Gpu::load(const std::vector<std::pair<View*, fs::path>>& all) {
    std::vector<std::function<void()>> jobs;
    for (const auto& [to, file] : all) jobs.push_back([this, to, file] { *to = packed(file); });
    together(jobs);
}

void Gpu::rest() {
    ctx->ClearState(), ctx->Flush();
    Com<IDXGIDevice3> d;
    if (SUCCEEDED(device.As(&d))) d->Trim();
    again();
    SetProcessWorkingSetSize(GetCurrentProcess(), SIZE_T(-1), SIZE_T(-1));
}

View Gpu::picture(const fs::path& file, bool srgb, bool mips) {
    static Com<IWICImagingFactory> factory;
    if (!factory) check(CoCreateInstance(CLSID_WICImagingFactory, nullptr, CLSCTX_INPROC_SERVER, IID_PPV_ARGS(&factory)), "picture reader");
    Com<IWICBitmapDecoder> decoder;
    Com<IWICBitmapFrameDecode> frame;
    Com<IWICFormatConverter> rgba;
    if (FAILED(factory->CreateDecoderFromFilename(file.c_str(), nullptr, GENERIC_READ, WICDecodeMetadataCacheOnDemand, &decoder))) fail("cannot open " + file.string());
    check(decoder->GetFrame(0, &frame), "picture frame");
    check(factory->CreateFormatConverter(&rgba), "picture converter");
    check(rgba->Initialize(frame.Get(), GUID_WICPixelFormat32bppRGBA, WICBitmapDitherTypeNone, nullptr, 0, WICBitmapPaletteTypeCustom), "picture format");
    UINT w, h;
    rgba->GetSize(&w, &h);
    std::vector<uint8_t> px(size_t(w) * h * 4);
    check(rgba->CopyPixels(nullptr, w * 4, UINT(px.size()), px.data()), "picture pixels");
    D3D11_TEXTURE2D_DESC d{w, h, mips ? 0u : 1u, 1, srgb ? DXGI_FORMAT_R8G8B8A8_UNORM_SRGB : DXGI_FORMAT_R8G8B8A8_UNORM, {1, 0}, D3D11_USAGE_DEFAULT, UINT(D3D11_BIND_SHADER_RESOURCE | (mips ? D3D11_BIND_RENDER_TARGET : 0)), 0, mips ? UINT(D3D11_RESOURCE_MISC_GENERATE_MIPS) : 0u};
    Com<ID3D11Texture2D> t;
    check(device->CreateTexture2D(&d, nullptr, &t), "picture texture");
    ctx->UpdateSubresource(t.Get(), 0, nullptr, px.data(), w * 4, 0);
    View view;
    check(device->CreateShaderResourceView(t.Get(), nullptr, &view), "picture view");
    if (mips) ctx->GenerateMips(view.Get());
    return view;
}

View Gpu::ink(const fs::path& file, int* count) {
    const std::string bytes = read(file);
    uint32_t head[4];
    if (bytes.size() < 16) fail("damaged file " + file.string());
    std::memcpy(head, bytes.data(), 16);
    const int w = int(head[1]), h = int(head[2]), n = int(head[3]);
    if (std::memcmp(bytes.data(), "RDN1", 4) || w < 8 || h < 8 || n < 1 || bytes.size() != 16 + size_t(w) * size_t(h) * size_t(n)) fail("damaged file " + file.string());
    int levels = 1;
    while ((std::max(w, h) >> levels) > 0) levels++;
    std::vector<std::vector<uint8_t>> keep;
    std::vector<D3D11_SUBRESOURCE_DATA> all;
    keep.reserve(size_t(n) * size_t(levels));
    for (int i = 0; i < n; i++) {
        std::vector<uint8_t> now(bytes.begin() + 16 + std::ptrdiff_t(i) * w * h, bytes.begin() + 16 + std::ptrdiff_t(i + 1) * w * h);
        for (int l = 0, a = w, b = h; l < levels; l++) {
            keep.push_back(now), all.push_back({keep.back().data(), UINT(a), 0});
            const int c = std::max(1, a / 2), d = std::max(1, b / 2);
            std::vector<uint8_t> half(size_t(c) * size_t(d));
            for (int y = 0; y < d; y++) for (int x = 0; x < c; x++) {
                const int x1 = std::min(a - 1, x * 2 + 1), y1 = std::min(b - 1, y * 2 + 1);
                half[size_t(y) * size_t(c) + size_t(x)] = uint8_t((now[size_t(y * 2) * size_t(a) + size_t(x * 2)] + now[size_t(y * 2) * size_t(a) + size_t(x1)] + now[size_t(y1) * size_t(a) + size_t(x * 2)] + now[size_t(y1) * size_t(a) + size_t(x1)] + 2) / 4);
            }
            now = std::move(half), a = c, b = d;
        }
    }
    D3D11_TEXTURE2D_DESC d{UINT(w), UINT(h), UINT(levels), UINT(n), DXGI_FORMAT_R8_UNORM, {1, 0}, D3D11_USAGE_IMMUTABLE, D3D11_BIND_SHADER_RESOURCE, 0, 0};
    Com<ID3D11Texture2D> t;
    check(device->CreateTexture2D(&d, all.data(), &t), "texts");
    D3D11_SHADER_RESOURCE_VIEW_DESC v{};
    v.Format = d.Format, v.ViewDimension = D3D11_SRV_DIMENSION_TEXTURE2DARRAY, v.Texture2DArray = {0, UINT(levels), 0, UINT(n)};
    View view;
    check(device->CreateShaderResourceView(t.Get(), &v, &view), "texts view");
    if (count) *count = n;
    return view;
}

View Gpu::canvas(int w, int h, Com<ID3D11Texture2D>* texture) {
    D3D11_TEXTURE2D_DESC d{UINT(w), UINT(h), 0, 1, DXGI_FORMAT_R8G8B8A8_UNORM_SRGB, {1, 0}, D3D11_USAGE_DEFAULT, UINT(D3D11_BIND_SHADER_RESOURCE | D3D11_BIND_RENDER_TARGET), 0, UINT(D3D11_RESOURCE_MISC_GENERATE_MIPS)};
    check(device->CreateTexture2D(&d, nullptr, texture->ReleaseAndGetAddressOf()), "canvas");
    View view;
    check(device->CreateShaderResourceView(texture->Get(), nullptr, &view), "canvas view");
    return view;
}

void Gpu::paint(ID3D11Texture2D* texture, ID3D11ShaderResourceView* view, const void* pixels, int stride) {
    ctx->UpdateSubresource(texture, 0, nullptr, pixels, UINT(stride), 0);
    ctx->GenerateMips(view);
}

View Gpu::buffer(const void* data, int stride, int count, Com<ID3D11Buffer>* dynamic) {
    D3D11_BUFFER_DESC d{UINT(stride * count), dynamic ? D3D11_USAGE_DYNAMIC : D3D11_USAGE_IMMUTABLE, D3D11_BIND_SHADER_RESOURCE, dynamic ? UINT(D3D11_CPU_ACCESS_WRITE) : 0u, D3D11_RESOURCE_MISC_BUFFER_STRUCTURED, UINT(stride)};
    D3D11_SUBRESOURCE_DATA s{data, 0, 0};
    Com<ID3D11Buffer> b;
    check(device->CreateBuffer(&d, data ? &s : nullptr, &b), "buffer");
    View view;
    check(device->CreateShaderResourceView(b.Get(), nullptr, &view), "buffer view");
    if (dynamic) *dynamic = b;
    return view;
}

void Gpu::write(ID3D11Buffer* buffer, const void* data, size_t bytes) {
    D3D11_MAPPED_SUBRESOURCE m;
    check(ctx->Map(buffer, 0, D3D11_MAP_WRITE_DISCARD, 0, &m), "buffer write");
    std::memcpy(m.pData, data, bytes);
    ctx->Unmap(buffer, 0);
}

void Gpu::use(const Shaders& s, ID3D11BlendState* blend, ID3D11DepthStencilState* depth) {
    ctx->VSSetShader(s.vs.Get(), nullptr, 0), ctx->PSSetShader(s.ps.Get(), nullptr, 0);
    ctx->OMSetBlendState(blend, nullptr, ~0u), ctx->OMSetDepthStencilState(depth, 0);
}

void Gpu::into(const Target& t, ID3D11DepthStencilView* depth) {
    ID3D11ShaderResourceView* none[40]{};
    ctx->PSSetShaderResources(0, 40, none);
    ctx->OMSetRenderTargets(1, t.rtv.GetAddressOf(), depth);
    const D3D11_VIEWPORT v{0, 0, float(t.w), float(t.h), 0, 1};
    const D3D11_RECT all{0, 0, t.w, t.h};
    ctx->RSSetViewports(1, &v), ctx->RSSetScissorRects(1, &all);
}

void Gpu::parts(const std::vector<D3D11_RECT>& all) {
    for (const D3D11_RECT& r : all) ctx->RSSetScissorRects(1, &r), ctx->Draw(3, 0);
}

void Gpu::views(int slot, std::initializer_list<ID3D11ShaderResourceView*> list, bool vertex) {
    ctx->PSSetShaderResources(slot, UINT(list.size()), list.begin());
    if (vertex) ctx->VSSetShaderResources(slot, UINT(list.size()), list.begin());
}

void Gpu::film(ID3D11Texture2D* texture, std::FILE* to) {
    D3D11_TEXTURE2D_DESC d;
    texture->GetDesc(&d);
    d.Usage = D3D11_USAGE_STAGING, d.BindFlags = 0, d.CPUAccessFlags = D3D11_CPU_ACCESS_READ, d.MiscFlags = 0;
    static Com<ID3D11Texture2D> copy;
    if (!copy) check(device->CreateTexture2D(&d, nullptr, &copy), "video frame");
    ctx->CopyResource(copy.Get(), texture);
    D3D11_MAPPED_SUBRESOURCE m;
    check(ctx->Map(copy.Get(), 0, D3D11_MAP_READ, 0, &m), "video frame read");
    for (UINT y = 0; y < d.Height; y++) std::fwrite(static_cast<const char*>(m.pData) + size_t(y) * m.RowPitch, 4, d.Width, to);
    ctx->Unmap(copy.Get(), 0);
}

void Gpu::save(ID3D11Texture2D* texture, const fs::path& file) {
    D3D11_TEXTURE2D_DESC d;
    texture->GetDesc(&d);
    d.Usage = D3D11_USAGE_STAGING, d.BindFlags = 0, d.CPUAccessFlags = D3D11_CPU_ACCESS_READ, d.MiscFlags = 0;
    Com<ID3D11Texture2D> copy;
    check(device->CreateTexture2D(&d, nullptr, &copy), "screenshot");
    ctx->CopyResource(copy.Get(), texture);
    D3D11_MAPPED_SUBRESOURCE m;
    check(ctx->Map(copy.Get(), 0, D3D11_MAP_READ, 0, &m), "screenshot read");
    const int w = d.Width, h = d.Height, row = (w * 3 + 3) & ~3;
    std::vector<uint8_t> px(size_t(row) * h);
    for (int y = 0; y < h; y++) {
        const auto* s = static_cast<const uint8_t*>(m.pData) + size_t(h - 1 - y) * m.RowPitch;
        for (int x = 0; x < w; x++) px[size_t(y) * row + x * 3] = s[x * 4 + 2], px[size_t(y) * row + x * 3 + 1] = s[x * 4 + 1], px[size_t(y) * row + x * 3 + 2] = s[x * 4];
    }
    ctx->Unmap(copy.Get(), 0);
    BITMAPFILEHEADER f{0x4D42, DWORD(54 + px.size()), 0, 0, 54};
    BITMAPINFOHEADER i{40, w, h, 1, 24, BI_RGB, DWORD(px.size()), 0, 0, 0, 0};
    std::ofstream out(file, std::ios::binary);
    out.write(reinterpret_cast<char*>(&f), 14).write(reinterpret_cast<char*>(&i), 40).write(reinterpret_cast<char*>(px.data()), std::streamsize(px.size()));
}

// Multiplies the finished picture, for soft changes from one world to the next.
void Gpu::dim(ID3D11RenderTargetView* to, int w, int h, float level) {
    if (level > 0.999f) return;
    if (!dim_) {
        D3D11_BLEND_DESC d{};
        auto& t = d.RenderTarget[0];
        t.BlendEnable = TRUE, t.SrcBlend = D3D11_BLEND_ZERO, t.DestBlend = D3D11_BLEND_BLEND_FACTOR, t.BlendOp = D3D11_BLEND_OP_ADD, t.SrcBlendAlpha = D3D11_BLEND_ZERO, t.DestBlendAlpha = D3D11_BLEND_ONE, t.BlendOpAlpha = D3D11_BLEND_OP_ADD, t.RenderTargetWriteMask = D3D11_COLOR_WRITE_ENABLE_ALL;
        check(device->CreateBlendState(&d, &dim_), "dimming"), dark_ = shaders("VSFull", "PSDark");
    }
    const float f[4] = {level, level, level, 1};
    const D3D11_VIEWPORT v{0, 0, float(w), float(h), 0, 1};
    const D3D11_RECT all{0, 0, w, h};
    ctx->OMSetRenderTargets(1, &to, nullptr), ctx->RSSetViewports(1, &v), ctx->RSSetScissorRects(1, &all);
    use(dark_, nullptr, depthOff.Get()), ctx->OMSetBlendState(dim_.Get(), f, ~0u);
    ctx->Draw(3, 0);
}

void Gpu::stamp(const char* name) {
    if (used_ == marks_.size()) {
        const D3D11_QUERY_DESC d{D3D11_QUERY_TIMESTAMP, 0};
        marks_.emplace_back(name, nullptr);
        check(device->CreateQuery(&d, &marks_.back().second), "clock");
    }
    marks_[used_].first = name, ctx->End(marks_[used_++].second.Get());
}

void Gpu::time(bool begin) {
    if (!span_) { const D3D11_QUERY_DESC d{D3D11_QUERY_TIMESTAMP_DISJOINT, 0}; check(device->CreateQuery(&d, &span_), "clock"); }
    if (begin) { timing_ = true, used_ = 0, ctx->Begin(span_.Get()), stamp("start"); return; }
    stamp("end"), ctx->End(span_.Get());
    D3D11_QUERY_DATA_TIMESTAMP_DISJOINT span;
    while (ctx->GetData(span_.Get(), &span, sizeof span, 0) == S_FALSE) SwitchToThread();
    std::vector<UINT64> at(used_);
    for (size_t i = 0; i < used_; i++) while (ctx->GetData(marks_[i].second.Get(), &at[i], sizeof(UINT64), 0) == S_FALSE) SwitchToThread();
    if (span.Disjoint) return;
    std::map<std::string, double> now;  // a mark names the step that has just ended
    for (size_t i = 1; i < used_; i++) {
        const std::string n = marks_[i].first;
        if (std::find(names_.begin(), names_.end(), n) == names_.end()) names_.push_back(n);
        now[n] += double(at[i] - at[i - 1]) * 1000 / double(span.Frequency);
    }
    for (const auto& [n, ms] : now) took_[n].push_back(ms);
    took_["all"].push_back(double(at[used_ - 1] - at[0]) * 1000 / double(span.Frequency));
}

void Gpu::report() {
    names_.push_back("all");
    for (const std::string& n : names_) { auto& v = took_[n]; std::sort(v.begin(), v.end()); if (!v.empty()) std::printf("%s %.2f  ", n.c_str(), v[v.size() / 10]); }
    std::printf("(ms on the graphics chip)\n");
}

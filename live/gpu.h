// Thin helpers over Direct3D 11: device, textures, buffers and shaders.
#pragma once
#include <d3d11.h>
#include <windows.h>
#include <wrl/client.h>

#include <cstdint>
#include <cstdio>
#include <filesystem>
#include <functional>
#include <map>
#include <string>
#include <vector>

template <class T> using Com = Microsoft::WRL::ComPtr<T>;
using View = Com<ID3D11ShaderResourceView>;

[[noreturn]] void fail(const std::string& what, HRESULT hr = S_OK);
inline void check(HRESULT hr, const char* what) { if (FAILED(hr)) fail(what, hr); }

struct Target {
    Com<ID3D11Texture2D> texture;
    Com<ID3D11RenderTargetView> rtv;
    View view;
    int w = 0, h = 0;
};

struct Shaders {
    Com<ID3D11VertexShader> vs;
    Com<ID3D11PixelShader> ps;
};

class Gpu {
public:
    Com<ID3D11Device> device;
    Com<ID3D11DeviceContext> ctx;
    Com<IDXGISwapChain> chain;
    Com<ID3D11RenderTargetView> screen;
    Com<ID3D11BlendState> opaque, add, over, trail;   // trail: only ever raises the wiped amount
    Com<ID3D11DepthStencilState> depthOff, depthWrite, depthRead, depthAlways;
    int width = 0, height = 0;

    void start(HWND window, int w, int h, const std::filesystem::path& shaderFile);
    Shaders shaders(const char* vs, const char* ps);
    Target target(int w, int h, DXGI_FORMAT format, bool mips = false);
    View packed(const std::filesystem::path& file);                     // our own .tex files
    // Several files at the same time. The jobs may only make things, never draw.
    static void together(const std::vector<std::function<void()>>& jobs);
    void load(const std::vector<std::pair<View*, std::filesystem::path>>& all);
    void rest();  // everything that was let go really leaves the memory
    View picture(const std::filesystem::path& file, bool srgb, bool mips = true);  // PNG and JPG
    View pixels(const void* data, int w, int h, DXGI_FORMAT format, int stride, int layers = 1);
    View ink(const std::filesystem::path& file, int* count);             // a stack of texts: how much ink on every point
    View canvas(int w, int h, Com<ID3D11Texture2D>* texture);            // a picture that we paint ourselves again and again
    void paint(ID3D11Texture2D* texture, ID3D11ShaderResourceView* view, const void* pixels, int stride);
    View buffer(const void* data, int stride, int count, Com<ID3D11Buffer>* dynamic = nullptr);
    void write(ID3D11Buffer* buffer, const void* data, size_t bytes);
    void use(const Shaders& s, ID3D11BlendState* blend, ID3D11DepthStencilState* depth);
    void into(const Target& t, ID3D11DepthStencilView* depth = nullptr);
    void whole(const Target& t) { const D3D11_RECT r{0, 0, t.w, t.h}; ctx->RSSetScissorRects(1, &r); }
    void parts(const std::vector<D3D11_RECT>& all);  // the full-screen triangle, but only inside these rectangles
    void views(int slot, std::initializer_list<ID3D11ShaderResourceView*> list, bool vertex = false);
    void film(ID3D11Texture2D* texture, std::FILE* to);  // one raw RGBA frame, for making a video
    void again();                                                       // sets the basic state once more, after everything was let go
    void dim(ID3D11RenderTargetView* to, int w, int h, float level);
    void save(ID3D11Texture2D* texture, const std::filesystem::path& file);  // BMP, for checking the result
    // For the speed test: how long each step takes by the clock of the graphics chip itself.
    void mark(const char* name) { if (timing_) stamp(name); }
    void time(bool begin);      // around one picture
    void report();              // the undisturbed pictures: a tenth of all were faster

private:
    std::string source_;
    std::filesystem::path shaderFile_;
    uint64_t source_sum_ = 0;
    Com<ID3D11RasterizerState> raster_;
    Com<ID3D11SamplerState> samplers_[4];
    Com<ID3D11BlendState> dim_;
    Shaders dark_;
    bool timing_ = false;
    Com<ID3D11Query> span_;
    std::vector<std::pair<const char*, Com<ID3D11Query>>> marks_;
    size_t used_ = 0;
    std::vector<std::string> names_;
    std::map<std::string, std::vector<double>> took_;
    void stamp(const char* name);
};

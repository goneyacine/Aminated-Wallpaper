// Rain, wind, thunder and the adhan, mixed softly with XAudio2.
#pragma once
#include <windows.h>
#include <xaudio2.h>
#include <xaudio2fx.h>

#include <algorithm>
#include <array>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <string>
#include <vector>

#pragma pack(push, 1)
struct MeterLevels { float *peak, *rms; UINT32 channels; };  // XAUDIO2FX_VOLUMEMETER_LEVELS, missing from this compiler's headers
#pragma pack(pop)

class Sound {
public:
    float volume = 0.6f;
    bool rainOn = true, adhanOn = true;
    float softer = 1;    // below 1 while the Quran is recited: rain and wind step back
    bool allOn = true;  // the small button in the panel: everything, the adhan too

    explicit Sound(const std::filesystem::path& folder) {
        // Without a sound device the room simply stays silent.
        if (FAILED(XAudio2Create(&engine_, 0, XAUDIO2_DEFAULT_PROCESSOR)) || FAILED(engine_->CreateMasteringVoice(&master_))) { stop(); return; }
        load(folder / "rain.wav", rain_, true), load(folder / "wind.wav", wind_, true), load(folder / "adhan.wav", adhan_, false);
        for (int i = 0; i < 3; i++) load(folder / ("thunder" + std::to_string(i) + ".wav"), thunder_[i], false);
        for (Clip* c : {&rain_, &wind_}) if (c->voice) c->voice->SetVolume(0), play(*c);
    }
    ~Sound() { stop(); }
    Sound(const Sound&) = delete;
    Sound& operator=(const Sound&) = delete;

    // Called every frame. `seen` is false while a window covers the desktop: the rain fades away, the adhan stays.
    void update(float dt, float rain, float wind, bool seen) {
        if (!engine_) return;
        const float volume = allOn ? this->volume : 0;
        soft_ += (softer - soft_) * std::min(1.f, dt * 1.5f);
        const float duck = (praying() ? 0.35f : 1) * soft_;  // the rain steps back for the adhan
        glide(rain_, (rainOn && seen ? 0.62f * rain + 0.02f : 0) * volume * duck, dt, 1.2f);
        glide(wind_, (rainOn && seen ? 0.13f * std::min(2.6f, wind * wind * 0.65f) : 0) * volume * duck, dt, 1.2f);
        glide(adhan_, adhanOn ? 0.42f * volume : 0, dt, 0.8f);
        for (Clip& t : thunder_) glide(t, rainOn && seen ? 0.50f * volume * duck * duck : 0, dt, 3);
        if (wait_ > 0 && (wait_ -= dt) <= 0 && rainOn && seen) play(thunder_[next_ % 3]), next_++;
        // behind a window nothing is heard: then the whole sound engine sleeps until the next adhan
        bool heard = rain_.level > 0.0004f || wind_.level > 0.0004f || wait_ > 0 || praying();
        for (const Clip& t : thunder_) heard |= queued(t);
        awake(heard);
    }
    void thunder(float seconds) { if (wait_ <= 0) wait_ = seconds; }
    void adhan() { if (adhanOn && allOn) awake(true), play(adhan_); }
    bool praying() const { return queued(adhan_); }
    bool asleep() const { return !awake_; }
    // For tests: everything runs as usual but nothing reaches the speakers, and the loudness can be read.
    HRESULT silent() {
        IUnknown* meter = nullptr;
        if (!master_) return E_FAIL;
        HRESULT hr = CreateAudioVolumeMeter(&meter);
        if (FAILED(hr)) return hr;
        XAUDIO2_VOICE_DETAILS d;
        master_->GetVoiceDetails(&d);
        XAUDIO2_EFFECT_DESCRIPTOR one{meter, TRUE, d.InputChannels};
        const XAUDIO2_EFFECT_CHAIN chain{1, &one};
        if (SUCCEEDED(hr = master_->SetEffectChain(&chain))) channels_ = d.InputChannels;
        master_->SetVolume(kWhisper), meter->Release();  // the meter sits behind the volume, so not quite zero
        return hr;
    }
    bool working() const { return engine_ != nullptr; }
    mutable HRESULT last = S_OK;
    std::array<float, 2> loudness() const {  // peak and average since the last call
        float peak[8]{}, rms[8]{};
        MeterLevels l{peak, rms, channels_};
        if (channels_ && channels_ <= 8) last = master_->GetEffectParameters(0, &l, sizeof l);
        return {*std::max_element(peak, peak + 8) / kWhisper, *std::max_element(rms, rms + 8) / kWhisper};
    }
    void hush() { if (adhan_.voice) adhan_.voice->Stop(), adhan_.voice->FlushSourceBuffers(); }

private:
    // A file seen as memory: Windows brings in only what is really played, and takes it back when others need the room.
    struct Bytes {
        const char* at = nullptr;
        size_t length = 0;
        Bytes() = default;
        Bytes(const Bytes&) = delete;
        Bytes& operator=(const Bytes&) = delete;
        ~Bytes() { if (at) UnmapViewOfFile(at); }
        void open(const std::filesystem::path& file) {
            const HANDLE f = CreateFileW(file.c_str(), GENERIC_READ, FILE_SHARE_READ, nullptr, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, nullptr);
            LARGE_INTEGER n{};
            if (f == INVALID_HANDLE_VALUE) return;
            if (const HANDLE m = GetFileSizeEx(f, &n) && n.QuadPart > 0 ? CreateFileMappingW(f, nullptr, PAGE_READONLY, 0, 0, nullptr) : nullptr) at = static_cast<const char*>(MapViewOfFile(m, FILE_MAP_READ, 0, 0, 0)), length = at ? size_t(n.QuadPart) : 0, CloseHandle(m);
            CloseHandle(f);
        }
        const char* data() const { return at; }
        size_t size() const { return length; }
        const char& operator[](size_t i) const { return at[i]; }
        void soon() const {  // fetch it before the sound begins
            WIN32_MEMORY_RANGE_ENTRY r{const_cast<char*>(at), length};
            if (at) PrefetchVirtualMemory(GetCurrentProcess(), 1, &r, 0);
        }
    };
    struct Clip {
        Bytes bytes;
        IXAudio2SourceVoice* voice = nullptr;
        size_t start = 0, size = 0;
        bool loop = false;
        float level = 0;
    };
    IXAudio2* engine_ = nullptr;
    IXAudio2MasteringVoice* master_ = nullptr;
    Clip rain_, wind_, adhan_, thunder_[3];
    static constexpr float kWhisper = 0.001f;
    float wait_ = 0, soft_ = 1;
    UINT32 channels_ = 0;
    int next_ = 0;

    void load(const std::filesystem::path& file, Clip& c, bool loop) {
        c.bytes.open(file);
        if (c.bytes.size() < 48 || std::memcmp(c.bytes.data(), "RIFF", 4)) return;
        WAVEFORMATEX format{};
        for (size_t p = 12; p + 8 <= c.bytes.size();) {
            uint32_t n;
            std::memcpy(&n, &c.bytes[p + 4], 4);
            if (!std::memcmp(&c.bytes[p], "fmt ", 4) && n >= 16) std::memcpy(&format, &c.bytes[p + 8], 16);
            if (!std::memcmp(&c.bytes[p], "data", 4)) { c.start = p + 8, c.size = std::min(size_t(n), c.bytes.size() - c.start); break; }
            p += 8 + size_t(n) + (n & 1);
        }
        c.loop = loop;
        if (c.size && format.nChannels) engine_->CreateSourceVoice(&c.voice, &format);
    }
    bool awake_ = true;
    void awake(bool on) { if (on != awake_ && engine_) awake_ = on, on ? void(engine_->StartEngine()) : engine_->StopEngine(); }
    static bool queued(const Clip& c) {
        XAUDIO2_VOICE_STATE s{};
        if (c.voice) c.voice->GetState(&s);
        return s.BuffersQueued > 0;
    }
    void play(Clip& c) {
        if (!c.voice) return;
        c.voice->Stop(), c.voice->FlushSourceBuffers(), c.bytes.soon();
        XAUDIO2_BUFFER b{};
        b.AudioBytes = UINT32(c.size), b.pAudioData = reinterpret_cast<const BYTE*>(c.bytes.data() + c.start), b.Flags = XAUDIO2_END_OF_STREAM, b.LoopCount = c.loop ? XAUDIO2_LOOP_INFINITE : 0;
        if (SUCCEEDED(c.voice->SubmitSourceBuffer(&b))) c.voice->Start();
    }
    static void glide(Clip& c, float to, float dt, float speed) {
        c.level += (to - c.level) * std::min(1.f, dt * speed);
        if (c.voice) c.voice->SetVolume(c.level);
    }
    void stop() {
        if (engine_) engine_->Release();
        engine_ = nullptr;
    }
};

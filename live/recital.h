// The Quran from the internet: whole surahs by many reciters, radio, and the live broadcasts from Makkah and Madinah.
// Windows itself plays them (Media Foundation). Nothing is loaded before somebody presses play, and nothing is kept afterwards.
#pragma once
#include <windows.h>
#include <mfapi.h>
#include <mfmediaengine.h>
#include <wincodec.h>
#include <wrl/client.h>

#include <algorithm>
#include <array>
#include <atomic>
#include <cstdint>
#include <cwchar>
#include <numeric>
#include <random>
#include <string>
#include <vector>

#include "surahs.h"

struct Source { enum Kind { Tv, Radio, Reciter } kind; const wchar_t *name, *about, *url; };

// Public broadcasts and recordings, as listed in the open directory of mp3quran.net; Radio Coran is from radioalgerie.dz.
constexpr Source kSources[] = {
    {Source::Tv, L"Makkah live", L"The Quran channel", L"https://win.holol.com/live/quran/playlist.m3u8"},
    {Source::Tv, L"Madinah live", L"The Sunnah channel", L"https://win.holol.com/live/sunnah/playlist.m3u8"},
    {Source::Radio, L"Radio Coran", L"Quran radio of Algeria", L"https://webradio1.tda.dz:8001/Coran_64K.mp3"},
    {Source::Radio, L"Many reciters", L"One after the other", L"https://backup.qurango.net/radio/mix"},
    // the reading of Warsh, as in the mushaf on the table
    {Source::Reciter, L"Al-Hussary", L"Warsh", L"mahmoud-husary/r3"},
    {Source::Reciter, L"Abdulbasit", L"Warsh", L"abdulbasit-abdulsamad/r2"},
    {Source::Reciter, L"Yassin al-Jazairi", L"Warsh", L"yassen-jazairi/r1"},
    {Source::Reciter, L"Rachid Belalia", L"Warsh", L"rachid-belalia/r1"},
    {Source::Reciter, L"Laayoun al-Kouchi", L"Warsh", L"laayoun-kouchi/r1"},
    {Source::Reciter, L"Omar al-Qazabri", L"Warsh", L"omar-kazabri/r1"},
    {Source::Reciter, L"Ibrahim al-Dosari", L"Warsh", L"ibrahim-dosari/r1"},
    // the reading of Hafs
    {Source::Reciter, L"Al-Hussary", L"Hafs", L"mahmoud-husary/r1"},
    {Source::Reciter, L"Abdulbasit", L"Hafs", L"abdulbasit-abdulsamad/r3"},
    {Source::Reciter, L"Abdulbasit", L"Hafs, slow", L"abdulbasit-abdulsamad/r1"},
    {Source::Reciter, L"Al-Minshawi", L"Hafs", L"muhammad-minshawi/r1"},
    {Source::Reciter, L"Al-Minshawi", L"Hafs, slow", L"muhammad-minshawi/r2"},
    {Source::Reciter, L"Mishary Alafasy", L"Hafs", L"mishary-alafasy/r1"},
    {Source::Reciter, L"Saud al-Shuraim", L"Hafs", L"saud-shuraim/r1"},
    {Source::Reciter, L"Maher al-Muaiqly", L"Hafs", L"maher-muaiqly/r1"},
    {Source::Reciter, L"Yasser al-Dosari", L"Hafs", L"yasser-dosari/r1"},
    {Source::Reciter, L"Saad al-Ghamdi", L"Hafs", L"saad-ghamdi/r1"},
    {Source::Reciter, L"Ali al-Hudhaifi", L"Hafs", L"ali-hudhaifi/r1"},
    {Source::Reciter, L"Muhammad Ayyub", L"Hafs", L"muhammad-ayyub/r1"},
    {Source::Reciter, L"Nasser al-Qatami", L"Hafs", L"nasser-qatami/r1"},
    {Source::Reciter, L"Ahmad al-Ajmy", L"Hafs", L"ahmad-ajmi/r1"},
    {Source::Reciter, L"Haitham al-Dakhin", L"Hafs", L"haitham-dukhain/r1"},
    // new ones only at the end: the settings remember a source by its number
};
constexpr int kSourceCount = int(std::size(kSources)), kStreams = 4, kFirstReciter = 4;

inline std::wstring addressOf(int source, int surah) {
    const Source& s = kSources[source];
    if (s.kind != Source::Reciter) return s.url;
    wchar_t n[16];
    swprintf(n, 16, L"/%03d.mp3", surah);
    return std::wstring(L"https://cdn.mp3quran.net/audio/") + s.url + n;
}

// Which surah follows which. Shuffled, every surah comes once before any comes again.
struct Order {
    enum After { Next, Shuffle, Repeat };
    int after = Next;
    explicit Order(unsigned seed = std::random_device{}()) : rng_(seed) { std::iota(all_.begin(), all_.end(), 1), mix(); }
    int step(int surah, int by) {  // by hand: +1 or -1
        if (after != Shuffle) return (surah - 1 + by + 114) % 114 + 1;
        const int i = int(std::find(all_.begin(), all_.end(), surah) - all_.begin());
        if (i == 113 && by > 0) { mix(); if (all_[0] == surah) std::swap(all_[0], all_[57]); return all_[0]; }
        return all_[size_t((i + by + 114) % 114)];
    }
    int ended(int surah) { return after == Repeat ? surah : step(surah, 1); }

private:
    std::array<int, 114> all_{};
    std::mt19937 rng_;
    void mix() { std::shuffle(all_.begin(), all_.end(), rng_); }
};

// Ends the recitation after a while, softly, for whoever falls asleep with it. Works once, then it is off again.
struct SleepTimer {
    enum { Off = 0, Surah = -1 };                              // or a number of minutes
    static constexpr int kChoices[] = {15, 30, 45, 60, 90, 120};
    static constexpr ULONGLONG kFade = 20000;                  // the voice becomes quiet over the last 20 seconds
    int minutes = Off;
    void set(int m, bool playing, ULONGLONG now) { minutes = m == Surah ? m : std::clamp(m, 0, 600), until_ = minutes > 0 && playing ? now + ULONGLONG(minutes) * 60000 : 0; }
    void begin(ULONGLONG now) { if (minutes > 0 && !until_) until_ = now + ULONGLONG(minutes) * 60000; }  // play was pressed: from now on it counts
    bool counts() const { return until_ != 0; }
    bool over(ULONGLONG now) const { return until_ && now >= until_; }
    float voice(ULONGLONG now) const { return !until_ || now + kFade <= until_ ? 1.f : now >= until_ ? 0.f : float(until_ - now) / float(kFade); }
    int left(ULONGLONG now) const { return !until_ || now >= until_ ? 0 : int((until_ - now + 59999) / 60000); }  // minutes, begun ones too

private:
    ULONGLONG until_ = 0;
};

class Recital {
public:
    enum State { Off, Loading, Playing, Paused, Failed };
    static constexpr int kW = 640, kH = 360;  // the picture of the live channels
    Order order;
    SleepTimer sleep;
    float volume = 0.7f;
    bool changed = false;  // source, surah, order or volume is another now: worth saving

    Recital() = default;
    ~Recital() { stop(); if (started_) mf_.end(); }
    Recital(const Recital&) = delete;
    Recital& operator=(const Recital&) = delete;

    void play() {
        close();
        sleep.begin(GetTickCount64());
        if (place_.of != key()) place_ = {};
        if (!started_) { if (!mf_.start || !mf_.end || !mf_.attributes || FAILED(mf_.start(MF_VERSION, MFSTARTUP_LITE))) { broken_ = wanted_ = true, since_ = GetTickCount64(); return; } started_ = true; }
        broken_ = !open(), wanted_ = true, held_ = false, since_ = GetTickCount64();
    }
    void stop() { close(), wanted_ = held_ = false, sleep.set(SleepTimer::Off, false, 0); }
    void sleepAfter(int minutes) { sleep.set(minutes, wanted_, GetTickCount64()); }
    // Where the timer has stopped a surah. The next time it goes on from there.
    struct Place { int of = 0, seconds = 0; };
    Place place() const { return place_; }
    void place(Place p) { place_ = p.of > 0 && p.seconds > 0 ? p : Place{}; }
    // The play button. A surah waits where it is; a live broadcast is simply left.
    void toggle() {
        if (!wanted_) play();
        else if (!surahs() || broken_ || state() == Failed) stop();
        else held_ = !held_;
    }
    void turn(int by) {  // the buttons beside it
        if (surahs()) surah_ = order.step(surah_, by);
        else source_ = (source_ + by + kStreams) % kStreams;
        changed = true;
        if (wanted_) play();
    }
    void louder(int by) { volume = std::clamp(std::round(volume * 10 + float(by)) / 10, 0.f, 1.f), changed = true, turned_ = GetTickCount64(); }
    // From the menu or the settings: does not start by itself, but goes on with the new choice if something plays.
    void choose(int source, int surah) {
        source = std::clamp(source, 0, kSourceCount - 1), surah = std::clamp(surah, 1, 114);
        if (source == source_ && surah == surah_) return;
        source_ = source, surah_ = surah, changed = true;
        if (wanted_) play();
    }

    // Call it every frame. `quiet`: the adhan is being called, or all sound is off.
    void update(float dt, bool quiet) {
        const ULONGLONG now_ = GetTickCount64();
        level_ += ((quiet || held_ ? 0 : volume * sleep.voice(now_)) - level_) * std::min(1.f, dt * 3);
        if (sleep.minutes == SleepTimer::Surah && !surahs()) sleep.set(SleepTimer::Off, false, 0);  // a broadcast has no last verse
        if (!wanted_) return;
        const bool ended = listener_ && listener_->ended && surahs();
        if (sleep.over(now_) || (ended && sleep.minutes == SleepTimer::Surah)) {
            const int at = ended || !surahs() ? 0 : int(time()) - int(SleepTimer::kFade / 1000);  // back to where the voice began to fade
            if (ended) surah_ = order.ended(surah_);
            place_ = at > 0 ? Place{key(), at} : Place{}, changed = true, stop();
            return;
        }
        if (ended) { surah_ = order.ended(surah_), changed = true, play(); return; }
        if (state() == Failed && GetTickCount64() - since_ > 12000) { play(); return; }  // a broken line is tried again
        if (!engine_) return;
        if (place_.of && listener_->ready) engine_->SetCurrentTime(place_.seconds), place_ = {}, changed = true;
        engine_->SetVolume(std::clamp(double(level_), 0.0, 1.0));
        const bool rest = held_ || (quiet && surahs());  // a surah waits for the adhan and then goes on
        if (rest != resting_ && (!rest || level_ < 0.02f)) resting_ = rest, rest ? engine_->Pause() : engine_->Play();
    }
    State state() const {
        if (!wanted_) return Off;
        if (broken_ || (listener_ && listener_->bad) || (listener_ && listener_->ended)) return Failed;
        if (listener_ && listener_->ready) return held_ || resting_ ? Paused : Playing;
        return GetTickCount64() - since_ > 25000 ? Failed : Loading;
    }
    bool on() const { return wanted_; }
    bool heard() const { return state() == Playing && !resting_ && level_ > 0.02f; }
    int source() const { return source_; }
    int surah() const { return surah_; }
    bool surahs() const { return kSources[source_].kind == Source::Reciter; }
    const Source& now() const { return kSources[source_]; }
    long error() const { return listener_ ? listener_->code.load() : 0; }
    double time() const { return engine_ ? engine_->GetCurrentTime() : 0; }
    double length() const { const double d = engine_ ? engine_->GetDuration() : 0; return d > 0 && d < 1e6 ? d : 0; }
    bool justTurned() const { return turned_ && GetTickCount64() - turned_ < 1800; }

    // The newest picture of a live channel, as BGRA. False when there is no new one.
    bool picture(std::vector<uint32_t>& to) {
        LONGLONG when;
        if (!engine_ || now().kind != Source::Tv || engine_->OnVideoStreamTick(&when) != S_OK) return false;
        if (!frame_) {
            Microsoft::WRL::ComPtr<IWICImagingFactory> f;
            if (FAILED(CoCreateInstance(CLSID_WICImagingFactory, nullptr, CLSCTX_INPROC_SERVER, IID_PPV_ARGS(&f))) || FAILED(f->CreateBitmap(kW, kH, GUID_WICPixelFormat32bppBGR, WICBitmapCacheOnLoad, &frame_))) return false;
        }
        const MFVideoNormalizedRect all{0, 0, 1, 1};
        const RECT r{0, 0, kW, kH};
        const MFARGB black{0, 0, 0, 255};
        if (FAILED(engine_->TransferVideoFrame(frame_.Get(), &all, &r, &black))) return false;
        to.resize(size_t(kW) * kH);
        return seen_ = SUCCEEDED(frame_->CopyPixels(nullptr, kW * 4, UINT(to.size() * 4), reinterpret_cast<BYTE*>(to.data())));
    }
    bool seen() const { return seen_; }  // a picture has arrived since play was pressed

private:
    struct Media {  // asked for at run time: some editions of Windows come without it, and then only the recitation is missing
        HMODULE dll = LoadLibraryW(L"mfplat.dll");
        decltype(&MFStartup) start = dll ? reinterpret_cast<decltype(&MFStartup)>(reinterpret_cast<void*>(GetProcAddress(dll, "MFStartup"))) : nullptr;
        decltype(&MFShutdown) end = dll ? reinterpret_cast<decltype(&MFShutdown)>(reinterpret_cast<void*>(GetProcAddress(dll, "MFShutdown"))) : nullptr;
        decltype(&MFCreateAttributes) attributes = dll ? reinterpret_cast<decltype(&MFCreateAttributes)>(reinterpret_cast<void*>(GetProcAddress(dll, "MFCreateAttributes"))) : nullptr;
    } mf_;
    struct Listener : IMFMediaEngineNotify {
        std::atomic<ULONG> count{1};
        std::atomic<bool> ready{false}, bad{false}, ended{false};
        std::atomic<long> code{0};
        STDMETHODIMP QueryInterface(REFIID id, void** to) override {
            if (id == __uuidof(IUnknown) || id == __uuidof(IMFMediaEngineNotify)) return *to = this, AddRef(), S_OK;
            return *to = nullptr, E_NOINTERFACE;
        }
        STDMETHODIMP_(ULONG) AddRef() override { return ++count; }
        STDMETHODIMP_(ULONG) Release() override { const ULONG n = --count; if (!n) delete this; return n; }
        STDMETHODIMP EventNotify(DWORD event, DWORD_PTR a, DWORD b) override {
            if (event == MF_MEDIA_ENGINE_EVENT_PLAYING || event == MF_MEDIA_ENGINE_EVENT_CANPLAY) ready = true, bad = false;  // while all sound is off it never gets to "playing"
            if (event == MF_MEDIA_ENGINE_EVENT_ERROR) bad = true, code = long(b ? b : DWORD(a));
            if (event == MF_MEDIA_ENGINE_EVENT_ENDED) ended = true;
            return S_OK;
        }
        virtual ~Listener() = default;
    };
    Microsoft::WRL::ComPtr<IMFMediaEngine> engine_;
    Microsoft::WRL::ComPtr<Listener> listener_;
    Microsoft::WRL::ComPtr<IWICBitmap> frame_;
    int source_ = kFirstReciter, surah_ = 1;
    bool started_ = false, wanted_ = false, broken_ = false, seen_ = false, held_ = false, resting_ = false;
    float level_ = 0;
    ULONGLONG since_ = 0, turned_ = 0;
    Place place_;
    int key() const { return surahs() ? source_ * 1000 + surah_ : 0; }

    void close() {
        broken_ = seen_ = resting_ = false;
        if (engine_) engine_->Shutdown();
        engine_.Reset(), listener_.Reset();
    }
    bool open() {
        Microsoft::WRL::ComPtr<IMFMediaEngineClassFactory> f;
        Microsoft::WRL::ComPtr<IMFAttributes> a;
        if (FAILED(CoCreateInstance(CLSID_MFMediaEngineClassFactory, nullptr, CLSCTX_INPROC_SERVER, IID_PPV_ARGS(&f))) || FAILED(mf_.attributes(&a, 2))) return false;
        listener_.Attach(new Listener);
        a->SetUnknown(MF_MEDIA_ENGINE_CALLBACK, listener_.Get()), a->SetUINT32(MF_MEDIA_ENGINE_VIDEO_OUTPUT_FORMAT, 87 /* DXGI_FORMAT_B8G8R8A8_UNORM */);
        if (FAILED(f->CreateInstance(now().kind == Source::Tv ? 0 : MF_MEDIA_ENGINE_AUDIOONLY, a.Get(), &engine_))) return false;
        BSTR url = SysAllocString(addressOf(source_, surah_).c_str());
        engine_->SetAutoPlay(TRUE), engine_->SetVolume(0);
        level_ = 0;
        const bool fine = SUCCEEDED(engine_->SetSource(url)) && SUCCEEDED(engine_->Play());
        SysFreeString(url);
        return fine;
    }
};

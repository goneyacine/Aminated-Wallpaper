// Another world: a real place outside, a room in front of it. Its light was made in Blender in separate pictures; here the sun, the weather and the people come alive.
// Included by main.cpp after Frame, which it shares with the desk.
#pragma once

struct PlaceFrame {  // must match the cbuffer in place.hlsl
    F4 lens, pitch, roomLens, roomPitch, step, dayLight, sunLight, mixes, sky, more, moonAt, crowd, crowd2, shadow, flag;
};

// The numbers that Blender wrote next to the pictures.
struct PlaceData {
    float half = 0.5f, shift = 0, pitch = 0, heading = 0, height = 30, clear = 30000, latitude = 36, crowd = 0, crowdX = 0, crowdY = 0, glass = 1, sway = 0, fire = 0, eastX = 0, northY = 0, lampX = -1, lampY = -1, lampR = 0.06f;
    float fireX = 0, fireY = 0, fireZ = 0, fireWide = 0, fireTall = 0, fireFar = 0, steamX = 0, steamY = 0, steamZ = 0;  // flames: at the room's own coordinates, or outside seen from the eye
    float umbrellas = 0;  // rows of the great shade umbrellas
    float mothX = 0, mothY = 0, mothZ = 0, mothReach = 0.3f;  // the light that moths and dust gather around
    float board = 0;  // the laptop shows a board editor
    F4 flag{};        // the cloth of the flag on the table, in the room picture
    std::vector<Swarm> swarms;
    struct Spot { int button; float left, top, right, bottom; };
    std::vector<Spot> spots;  // the buttons of the radio or the television
    explicit PlaceData(const fs::path& file) {
        std::ifstream in(file);
        if (!in) fail("cannot open " + file.string());
        const std::pair<const char*, float*> all[] = {{"half", &half}, {"shift", &shift}, {"pitch", &pitch}, {"heading", &heading}, {"height", &height}, {"clear", &clear}, {"latitude", &latitude}, {"crowd", &crowd}, {"crowdx", &crowdX}, {"crowdy", &crowdY}, {"glass", &glass},
                                                      {"sway", &sway}, {"fire", &fire}, {"eyex", &eastX}, {"eyey", &northY}, {"lampx", &lampX}, {"lampy", &lampY}, {"lampr", &lampR},
                                                      {"firex", &fireX}, {"firey", &fireY}, {"firez", &fireZ}, {"firewide", &fireWide}, {"firetall", &fireTall}, {"firefar", &fireFar}, {"steamx", &steamX}, {"steamy", &steamY}, {"steamz", &steamZ},
                                                      {"mothx", &mothX}, {"mothy", &mothY}, {"mothz", &mothZ}, {"mothreach", &mothReach}, {"umbrellas", &umbrellas}, {"board", &board}};
        for (std::string line; std::getline(in, line);) {
            const size_t e = line.find('=');
            if (e == line.npos) continue;
            if (line.compare(0, e, "button") == 0) {
                Spot s;
                std::istringstream v(line.substr(e + 1));
                if (v >> s.button >> s.left >> s.top >> s.right >> s.bottom && s.button >= 1 && s.button <= 5) spots.push_back(s);
                continue;
            }
            if (line.compare(0, e, "flag") == 0) {
                std::istringstream v(line.substr(e + 1));
                if (!(v >> flag.x >> flag.y >> flag.z >> flag.w)) flag = {};
                continue;
            }
            if (line.compare(0, e, "swarm") == 0) {
                Swarm s;
                std::istringstream v(line.substr(e + 1));
                if (v >> s.kind >> s.count >> s.strength >> s.near_ >> s.far_ >> s.low >> s.high >> s.size >> s.tone >> s.night && s.kind >= 0 && s.kind < Swarm::Kinds && s.count > 0 && s.count <= 2000) swarms.push_back(s);
                continue;
            }
            for (const auto& [name, to] : all) if (line.compare(0, e, name) == 0) *to = std::strtof(line.c_str() + e + 1, nullptr);
        }
    }
};

class Place : public World {
public:
    Place(Gpu& g, const fs::path& home, const fs::path& folder, int w, int h) : g_(g), home_(home), data_(folder / "world.ini"), w_(w), h_(h) {
        folder_ = folder, areas(folder / "tiles.bin"), pictures();
        for (const char k : folder.filename().string()) seed_ += k;  // every world shows other texts
        far_ = g_.shaders("VSFull", "PSFar"), front_ = g_.shaders("VSFull", "PSRoomFront"), open_ = g_.shaders("VSFull", "PSRoomOpen"), walker_ = g_.shaders("VSWalker", "PSWalker"), shade_ = g_.shaders("VSShade", "PSShade"), flames_ = g_.shaders("VSFire", "PSFire"), vapor_ = g_.shaders("VSFire", "PSVapor");
        if (!data_.swarms.empty()) for (int i = 0; i < 4; i++) mote_[i] = g_.shaders("VSMote", std::array{"PSMoteFar", "PSBird", "PSPetal", "PSMoteNear"}[size_t(i)]);
        bright_ = g_.shaders("VSFull", "PSBright"), down_ = g_.shaders("VSFull", "PSDown"), up_ = g_.shaders("VSFull", "PSUp"), film_ = g_.shaders("VSFull", "PSFilm");
        D3D11_BUFFER_DESC c{sizeof(Frame), D3D11_USAGE_DYNAMIC, D3D11_BIND_CONSTANT_BUFFER, D3D11_CPU_ACCESS_WRITE, 0, 0}, p = c;
        p.ByteWidth = sizeof(PlaceFrame);
        check(g_.device->CreateBuffer(&c, nullptr, &cb_), "frame constants"), check(g_.device->CreateBuffer(&p, nullptr, &pb_), "place constants");
        p.ByteWidth = sizeof(F4);
        check(g_.device->CreateBuffer(&p, nullptr, &fb_), "fire constants");
        p.ByteWidth = 3 * sizeof(F4);
        check(g_.device->CreateBuffer(&p, nullptr, &sb_), "swarm constants");
        if (data_.umbrellas > 0) {
            canopy_ = g_.shaders("VSCanopy", "PSCanopy"), canopyShade_ = g_.shaders("VSCanopyShade", "PSCanopyShade");
            p.ByteWidth = sizeof(F4);
            check(g_.device->CreateBuffer(&p, nullptr, &ub_), "umbrella constants");
            D3D11_TEXTURE2D_DESC t{UINT(w_), UINT(h_), 1, 1, DXGI_FORMAT_D32_FLOAT, {1, 0}, D3D11_USAGE_DEFAULT, D3D11_BIND_DEPTH_STENCIL, 0, 0};
            Com<ID3D11Texture2D> d2;
            check(g_.device->CreateTexture2D(&t, nullptr, &d2), "umbrella depth"), check(g_.device->CreateDepthStencilView(d2.Get(), nullptr, &canopyDepth_), "umbrella depth");
        }
        if (data_.crowd == 1) crowd_ = std::make_unique<crowd::Haram>();
        if (data_.crowd == 2) crowd_ = std::make_unique<crowd::Nabawi>();
        if (data_.crowd == 3) crowd_ = std::make_unique<crowd::Aqsa>();
        if (crowd_) people_ = g_.buffer(nullptr, sizeof(crowd::Person), kPeople, &peopleBuffer_);
        // the lamp of the room can be clicked
        for (int y = 0; y < Touch::kH; y++) for (int x = 0; x < Touch::kW; x++) {
            const float u = (float(x) + 0.5f) / Touch::kW - data_.lampX, v = ((float(y) + 0.5f) / Touch::kH - data_.lampY) * float(h_) / float(w_);
            int what = u * u + v * v < data_.lampR * data_.lampR ? 1 : 0;
            const float sx = (float(x) + 0.5f) / Touch::kW, sy = (float(y) + 0.5f) / Touch::kH;
            for (const auto& s : data_.spots) if (sx >= s.left && sx <= s.right && sy >= s.top && sy <= s.bottom) what = Touch::Player + s.button - 1;
            touch.show(y * Touch::kW + x, uint8_t(what));
        }
        cardView_ = g_.canvas(PlayerCard::kW, PlayerCard::kH, &cardPaper_);
        if (data_.board > 0) board_ = std::make_unique<pcb::Screen>(), boardView_ = g_.canvas(pcb::Screen::kW, pcb::Screen::kH, &boardPaper_);
    }

    // Behind a window for a while: all pictures leave the memory. People, weather and lamps are kept.
    void rest() override {
        if (resting) return;
        resting = true, loaded_ = -1;
        for (View* v : {std::addressof(outDay_), std::addressof(outNight_), std::addressof(outInfo_), std::addressof(outDepth_), std::addressof(inDay_), std::addressof(inLamp_), std::addressof(inFire_), std::addressof(inInfo_), std::addressof(inDepth_), std::addressof(noise_), std::addressof(right_), std::addressof(left_), std::addressof(verses_), std::addressof(wide_), std::addressof(small_)}) v->Reset();
        for (int i = 0; i < 5; i++) outSun_[i].Reset(), inSun_[i].Reset();
        clouds_ = {}, out_ = {}, room_ = {};
        for (Target& t : glow_) t = {};
        g_.rest();
    }
    void wake() override { if (resting) resting = false, day_ = -1, pictures(); }

    void draw(double now, const SYSTEMTIME& clock, double wall, float dt, ID3D11RenderTargetView* screen, int sw, int sh) override {
        if (clock.wDay != day_) {
            day_ = clock.wDay;
            const auto [right, left] = mushafPages(clock);
            right_ = g_.picture(home_ / "data/pages" / right, true), left_ = g_.picture(home_ / "data/pages" / left, true);
        }
        const Weather w = this->now = forced.rain >= 0 ? forced : weather::at(wall);
        const float verse = float(notes::text(notes::dayNumber(clock) + seed_, verseCount_));
        const auto a = notes::card(wall, 0, wideCount_, seed_), z = notes::card(wall, 1, smallCount_, seed_);
        frame_.note[0] = {verse, verse, 1, 0}, frame_.note[2] = {float(a.before), float(a.now), a.fade, 0}, frame_.note[6] = {float(z.before), float(z.now), z.fade, 0};
        hands();
        if (card && card->version != cardShown_) cardShown_ = card->version, g_.paint(cardPaper_.Get(), cardView_.Get(), card->pixels(), PlayerCard::kW * 4);
        if (board_ && board_->step(dt)) g_.paint(boardPaper_.Get(), boardView_.Get(), board_->pixels(), pcb::Screen::kW * 4);
        fill(now, w, min(dt, 0.1f));
        suns();
        auto* c = g_.ctx.Get();
        ID3D11Buffer* b[] = {cb_.Get()};
        ID3D11Buffer* q[] = {pb_.Get()};
        c->VSSetConstantBuffers(0, 1, b), c->PSSetConstantBuffers(0, 1, b), c->VSSetConstantBuffers(3, 1, q), c->PSSetConstantBuffers(3, 1, q);
        g_.mark("texts");
        // ---- outside
        const Where& where = wet_ > 0.02f && data_.glass > 0 ? wetWhere_ : dry_;  // drops on the glass bend the view a little
        g_.into(out_);
        if (!where.outside.empty()) { const float black[4]{}; c->ClearRenderTargetView(out_.rtv.Get(), black); }
        g_.views(0, {outDay_.Get(), outSun_[from_].Get(), outSun_[from_ + 1].Get(), outNight_.Get(), outInfo_.Get(), outDepth_.Get(), nullptr, clouds_.view.Get(), noise_.Get()}, true);
        g_.use(far_, g_.opaque.Get(), g_.depthOff.Get());
        if (where.outside.empty()) c->Draw(3, 0); else g_.parts(where.outside), g_.whole(out_);
        g_.mark("outside");
        const UINT many = UINT(data_.umbrellas) * 13;
        const bool shades = many > 0;
        if (shades) {
            const F4 u{umbrellaOpen_, float(many), -119.5f, 25.5f};
            g_.write(ub_.Get(), &u, sizeof u);
            ID3D11Buffer* k[] = {ub_.Get()};
            c->VSSetConstantBuffers(6, 1, k), c->PSSetConstantBuffers(6, 1, k);
            if (umbrellaOpen_ > 0.05f && frame_.daySky.w > 0.02f) g_.use(canopyShade_, g_.over.Get(), g_.depthOff.Get()), c->Draw(many * 6, 0);
        }
        if (crowd_ && !crowd_->out.empty()) {
            const UINT n = UINT(min(crowd_->out.size(), size_t(kPeople)));
            g_.write(peopleBuffer_.Get(), crowd_->out.data(), n * sizeof(crowd::Person));
            g_.views(20, {people_.Get()}, true);
            g_.use(shade_, g_.over.Get(), g_.depthOff.Get()), c->Draw(n * 6, 0);
            g_.use(walker_, g_.over.Get(), g_.depthOff.Get()), c->Draw(n * 6, 0);
        }
        auto fire = [&](const F4& at, const Shaders& s, ID3D11BlendState* how) {
            g_.write(fb_.Get(), &at, sizeof at);
            ID3D11Buffer* f[] = {fb_.Get()};
            c->VSSetConstantBuffers(4, 1, f), c->PSSetConstantBuffers(4, 1, f), g_.views(8, {noise_.Get()}, true);
            g_.use(s, how, g_.depthOff.Get()), c->Draw(6, 0);
        };
        if (shades) {  // above everyone's head
            c->ClearDepthStencilView(canopyDepth_.Get(), D3D11_CLEAR_DEPTH, 1, 0);
            c->OMSetRenderTargets(1, out_.rtv.GetAddressOf(), canopyDepth_.Get());
            g_.use(canopy_, g_.opaque.Get(), g_.depthWrite.Get()), c->Draw(many * (12 * 12 + 8) * 6, 0);
            c->OMSetRenderTargets(1, out_.rtv.GetAddressOf(), nullptr);
        }
        if (data_.fireTall > 0 && data_.fireFar > 0) fire(fireAt_, flames_, g_.add.Get());
        fly(w, true);
        g_.mark("people+birds");
        // ---- the room in front
        g_.into(room_);
        g_.views(9, {inDay_.Get(), inSun_[from_].Get(), inSun_[from_ + 1].Get(), inLamp_.Get(), nullptr, inInfo_.Get(), inDepth_.Get(), inFire_.Get(), out_.view.Get(), right_.Get(), left_.Get()});
        g_.views(33, {verses_.Get(), nullptr, wide_.Get(), small_.Get(), boardView_.Get(), cardView_.Get()});
        if (where.outside.empty()) g_.use(front_, g_.opaque.Get(), g_.depthOff.Get()), c->Draw(3, 0);
        else {
            g_.use(open_, g_.opaque.Get(), g_.depthOff.Get()), g_.parts(where.window);
            g_.use(front_, g_.opaque.Get(), g_.depthOff.Get()), g_.parts(where.rest), g_.whole(room_);
        }
        g_.mark("room");
        if (data_.fireTall > 0 && data_.fireFar <= 0) fire(fireAt_, flames_, g_.add.Get());
        if (data_.steamZ > 0) fire(steamAt_, vapor_, g_.over.Get());
        fly(w, false);
        g_.mark("small");
        // ---- glow, then film color, as at the desk
        auto pass = [&](const Shaders& s, const Target& a, const Target& to) { g_.into(to), g_.views(0, {a.view.Get()}), g_.use(s, g_.opaque.Get(), g_.depthOff.Get()), c->Draw(3, 0); };
        ID3D11ShaderResourceView* none[40]{};
        c->PSSetShaderResources(0, 40, none);
        pass(bright_, room_, glow_[0]);
        for (int i = 1; i < kGlow; i++) pass(down_, glow_[i - 1], glow_[i]);
        for (int i = kGlow - 1; i > 0; i--) g_.into(glow_[i - 1]), g_.views(0, {glow_[i].view.Get()}), g_.use(up_, g_.add.Get(), g_.depthOff.Get()), c->Draw(3, 0);
        c->PSSetShaderResources(0, 40, none), c->VSSetShaderResources(0, 40, none);
        g_.mark("glow");
        c->OMSetRenderTargets(1, &screen, nullptr);
        const D3D11_VIEWPORT out{0, 0, float(sw), float(sh), 0, 1};
        const D3D11_RECT all{0, 0, sw, sh};
        c->RSSetViewports(1, &out), c->RSSetScissorRects(1, &all);
        g_.views(0, {room_.view.Get(), glow_[0].view.Get()});
        g_.use(film_, g_.opaque.Get(), g_.depthOff.Get()), c->Draw(3, 0);
        g_.mark("film");
    }

private:
    void pictures() {
        const fs::path d = home_ / "data";
        std::vector<std::pair<View*, fs::path>> all;
        for (const auto& [v, n] : std::initializer_list<std::pair<View*, const char*>>{{std::addressof(outDay_), "out_day"}, {std::addressof(outNight_), "out_night"}, {std::addressof(outInfo_), "out_info"}, {std::addressof(outDepth_), "out_depth"}, {std::addressof(inDay_), "in_day"}, {std::addressof(inLamp_), "in_lamp"}, {std::addressof(inInfo_), "in_info"}, {std::addressof(inDepth_), "in_depth"}}) all.push_back({v, folder_ / (std::string(n) + ".tex")});
        if (data_.fire > 0) all.push_back({std::addressof(inFire_), folder_ / "in_fire.tex"});
        all.push_back({std::addressof(noise_), d / "noise.tex"});
        std::vector<std::function<void()>> jobs;
        for (const auto& [to, file] : all) jobs.push_back([this, to, file] { *to = g_.packed(file); });
        jobs.push_back([&] { verses_ = g_.ink(d / "notes_verse_large.bin", &verseCount_); }), jobs.push_back([&] { wide_ = g_.ink(d / "notes_wide.bin", &wideCount_); }), jobs.push_back([&] { small_ = g_.ink(d / "notes_small.bin", &smallCount_); });
        Gpu::together(jobs);
        clouds_.open(g_, d / "clouds.tex");
        out_ = g_.target(w_, h_, DXGI_FORMAT_R16G16B16A16_FLOAT), room_ = g_.target(w_, h_, DXGI_FORMAT_R16G16B16A16_FLOAT);
        for (int i = 0; i < kGlow; i++) glow_[i] = g_.target(max(4, w_ >> (i + 1)), max(4, h_ >> (i + 1)), DXGI_FORMAT_R11G11B10_FLOAT);
    }
    static constexpr int kGlow = 6, kPeople = 12000;
    static constexpr float kPi = 3.14159265f, kCenter = 9;  // the saved clouds have their middle 9 degrees to the right
    Gpu& g_;
    fs::path home_;
    PlaceData data_;
    int verseCount_ = 1, wideCount_ = 1, smallCount_ = 1, seed_ = 0, day_ = -1, w_, h_, from_ = 0;
    double nextBolt_ = 0, bolt_ = -100, lastHour_ = 0;
    float boltSide_ = 0, lampLevel_ = 1, fire_ = 1, gust_ = 1;
    Frame frame_{};
    PlaceFrame place_{};
    Com<ID3D11DepthStencilView> canopyDepth_;
    Com<ID3D11Buffer> ub_;
    float umbrellaOpen_ = -1;
    // What has to be drawn where. Worked out beforehand by tiles.py for every place the eye can wander to.
    struct Where { Areas::Parts outside, window, rest; } dry_, wetWhere_;
    fs::path folder_;
    int loaded_ = -1;

    void areas(const fs::path& file) {
        const Areas a(file, w_, h_);
        if (!a.known()) return;
        dry_ = {a.cut([&](int x, int y) { return (a.at(x, y) & 1) != 0; }), a.cut([&](int x, int y) { return a.at(x, y) == 1; }), a.cut([&](int x, int y) { return a.at(x, y) != 1; })};
        wetWhere_ = dry_;
        wetWhere_.outside = a.cut([&](int x, int y) { for (int v = -2; v <= 2; v++) for (int u = -3; u <= 3; u++) if (a.at(x + u, y + v) & 1) return true; return false; });
    }
    // Only the two suns between which the day is now are kept, and none at night.
    void suns() {
        const int want = frame_.daySky.w > 0 ? from_ : -1;
        if (want == loaded_) return;
        std::vector<std::pair<View*, fs::path>> all;
        for (int i = 0; i < 5; i++) {
            const bool keep = want >= 0 && (i == want || i == want + 1);
            if (!keep) outSun_[i].Reset(), inSun_[i].Reset();
            else if (!outSun_[i]) all.push_back({std::addressof(outSun_[i]), folder_ / ("out_sun" + std::to_string(i) + ".tex")}), all.push_back({std::addressof(inSun_[i]), folder_ / ("in_sun" + std::to_string(i) + ".tex")});
        }
        g_.load(all);
        loaded_ = want;
    }
    std::unique_ptr<crowd::Crowd> crowd_;
    View people_;
    Com<ID3D11Buffer> cb_, pb_, fb_, sb_, peopleBuffer_;
    Target out_, room_, glow_[kGlow];
    Clouds clouds_;
    View outDay_, outNight_, outInfo_, outDepth_, outSun_[5], inDay_, inLamp_, inFire_, inInfo_, inDepth_, inSun_[5], noise_, right_, left_, verses_, wide_, small_, cardView_, boardView_;
    Com<ID3D11Texture2D> cardPaper_, boardPaper_;
    std::unique_ptr<pcb::Screen> board_;
    int cardShown_ = -1;
    F4 fireAt_{}, steamAt_{};
    Shaders canopy_, canopyShade_, mote_[4], far_, open_, front_, walker_, shade_, flames_, vapor_, bright_, down_, up_, film_;

    // Draws what lives outside, before the room, or inside, after it.
    void fly(const Weather& w, bool outside) {
        auto* c = g_.ctx.Get();
        for (const Swarm& s : data_.swarms) {
            if ((s.kind == Swarm::Fireflies || s.kind == Swarm::Birds || s.kind == Swarm::Ice) != outside) continue;
            const float awake = s.awake(w, frame_.daySky.w);
            const int n = int(float(s.count) * awake + 0.5f);
            if (n < 1) continue;
            const F4 v[3] = {{float(s.kind), s.strength * (s.kind == Swarm::Birds ? 1 : min(1.f, awake * 1.5f)), s.near_, s.far_}, {s.low, s.high, s.size, s.tone}, {data_.mothX - 0.10f, data_.mothY + 1.50f, data_.mothZ - 1.42f, data_.mothReach}};
            g_.write(sb_.Get(), v, sizeof v);
            ID3D11Buffer* b[] = {sb_.Get()};
            c->VSSetConstantBuffers(5, 1, b), c->PSSetConstantBuffers(5, 1, b), g_.views(8, {noise_.Get()}, true);
            if (outside) g_.views(5, {outDepth_.Get()});
            const int look = s.kind == Swarm::Birds ? 1 : s.kind == Swarm::Petals ? 2 : outside ? 0 : 3;
            g_.use(mote_[look], look == 1 || look == 2 || s.kind == Swarm::Moths ? g_.over.Get() : g_.add.Get(), g_.depthOff.Get()), c->Draw(UINT(n) * 6, 0);
        }
    }
    void hands() {
        touch.check();
        for (const Touch::Event& e : touch.take()) {
            if (e.kind != Touch::Event::Down) continue;
            if (e.what == 1) lampOn = !lampOn, switched = true;
            if (e.what >= Touch::Player && e.what < Touch::Player + 5) pressed = e.what - Touch::Player;
        }
    }

    void fill(double now, const Weather& w, float dt) {
        const float t = float(std::fmod(now, 36000.0));
        const double hour = utc.wHour + utc.wMinute / 60.0 + utc.wSecond / 3600.0;
        const sky::Light s = sky::lightAt(utc.wYear, utc.wMonth, utc.wDay, hour);
        const auto [noon, sunset] = prayer::noonAndSunset(utc.wYear, utc.wMonth, utc.wDay);
        const float share = float(std::clamp(std::remainder(hour - noon, 24.0) / (sunset - noon) * 0.5 + 0.5, 0.0, 1.0));
        from_ = 0;
        while (from_ < 3 && share >= sky::kShares[from_ + 1]) from_++;
        const float mix = ease(0, 1, (share - sky::kShares[from_]) / (sky::kShares[from_ + 1] - sky::kShares[from_]));
        // lightning
        if (now > nextBolt_) {
            if (w.storm > 0.6f && nextBolt_ > 0) bolt_ = now, boltSide_ = hash(float(now)), struck = true;
            nextBolt_ = now + 14 + 46 * hash(t + 3);
        }
        const float b = float(now - bolt_);
        float glow = b < 1.4f ? (std::exp(-b * 9) + 0.8f * std::exp(-std::fabs(b - 0.17f) * 16) + 0.35f * std::exp(-std::fabs(b - 0.42f) * 12)) * smoothOut(b) : 0;
        if (flash >= 0) glow = flash;
        lampLevel_ += ((lampOn ? 1.f : 0.f) - lampLevel_) * (1 - std::exp(-dt * 9));
        fire_ = 0.86f + 0.09f * std::sin(t * 9.1f) * std::sin(t * 5.7f) + 0.07f * std::sin(t * 13.3f + 2 * std::sin(t * 2.1f));
        gust_ = 0.80f + 0.32f * std::sin(t * 0.19f) * std::sin(t * 0.071f + 1) + 0.10f * std::sin(t * 0.83f);
        // light of sky and sun under these clouds
        const float grey = w.cloud * 0.55f, flat = (s.sky[0] + s.sky[1] + s.sky[2]) / 3, shade = (1 - 0.32f * w.cloud) * (1 - 0.22f * s.dusk), through = std::pow(1 - min(1.f, w.cloud), 0.75f) * (w.cloud > 0.97f ? 0.f : 1.f), power = 2.6f * s.sun * through * (1 + 0.5f * s.dusk) * (1 - 0.72f * w.dust), dark = max(s.lamps, 0.55f * w.storm);
        const float tan_[3] = {1.10f, 0.82f, 0.55f};
        float day[3], sun[3];
        for (int i = 0; i < 3; i++) day[i] = (s.sky[i] + (flat - s.sky[i]) * grey) * shade * (1 + (tan_[i] - 1) * w.dust), sun[i] = s.tone[i] * power;
        const auto way = sky::overPlace(share, data_.latitude, data_.heading);
        const float el = min(way[1], max(s.high, -8.f)), a = (way[0] + kCenter) * kPi / 180, e = el * kPi / 180;
        const auto sky2 = clouds_.at(g_, t);
        const float cold = ease(12, 4, s.high);
        frame_.C1 = {0, 0, 0, t}, frame_.screen = {float(w_), float(h_), 1.f / float(w_), 1.f / float(h_)};
        frame_.light = {glow, 0, w.moon, mosque}, frame_.air = {w.rain, w.fog, w.wind * gust_, t};
        frame_.skyMix = {sky2.a, sky2.b, sky2.share, boltSide_};
        frame_.daySky = {day[0], day[1], day[2], s.day}, frame_.sunTone = {sun[0], sun[1], sun[2], w.cloud};
        frame_.sunWay = {std::sin(a) * std::cos(e), std::cos(a) * std::cos(e), std::sin(e), mix};
        frame_.lamps = {dark, 1, lampLevel_, 1}, frame_.snowy = {w.snow, w.cover, cold, s.dusk};
        g_.write(cb_.Get(), &frame_, sizeof frame_);

        PlaceFrame& p = place_;
        const float tilt = data_.pitch * kPi / 180, room = std::atan((1.42f - 1.111f) / 2.2f), hw = 18.f / 26 * 2048 / 1920, turn = data_.heading * kPi / 180;
        const float ex = 0.022f * std::sin(t * 0.043f) + 0.006f * std::sin(t * 0.117f), ey = 0.010f * std::sin(t * 0.031f + 2), ez = 0.012f * std::sin(t * 0.037f + 1);  // the eye wanders a little
        p.lens = {data_.half, data_.half * 9 / 16, data_.shift, 2048.f / 1920}, p.pitch = {std::cos(tilt), std::sin(tilt), data_.height, data_.clear};
        p.roomLens = {hw, hw * 9 / 16, 2048.f / 1920, 0}, p.roomPitch = {std::cos(room), -std::sin(room), data_.glass, data_.sway};
        p.step = {ex, ey, ez, t};
        p.dayLight = {day[0], day[1], day[2], s.day}, p.sunLight = {sun[0], sun[1], sun[2], mix};
        p.mixes = {dark, lampLevel_ * (1 - 0.55f * s.day), data_.fire * fire_, w.moon * (0.35f + 0.65f * fullness())};
        p.sky = {w.rain, w.snow, w.wind * gust_, w.fog}, p.more = {w.dust, w.cloud, glow, s.dusk};
        wet_ += ((w.rain > 0.05f ? min(1.f, w.rain * 1.3f) : 0.f) - wet_) * (1 - std::exp(-dt / (w.rain > 0.05f ? 12.f : 90.f)));
        if (first_) wet_ = min(1.f, w.rain * 1.3f), first_ = false;
        const float ma = (kCenter - 11) * kPi / 180, me = 9.6f * kPi / 180;
        p.moonAt = {std::sin(ma) * std::cos(me), std::cos(ma) * std::cos(me), std::sin(me), phase()};
        p.crowd = {data_.crowd, data_.eastX, data_.northY, std::cos(turn)};
        const float sa = way[0] * kPi / 180, reach = 1.68f * min(3.2f, 1 / std::tan(max(4.f, way[1]) * kPi / 180));  // shadows, away from the sun
        p.shadow = {-std::sin(sa) * reach, -std::cos(sa) * reach, std::clamp(sun[1] * 0.55f, 0.f, 1.f), 0};
        if (data_.umbrellas > 0) {  // open from an hour after sunrise until an hour before sunset, closed in a storm. It takes three minutes
            const double rise = 2 * noon - sunset, h2 = std::remainder(hour - noon, 24.0) + noon;
            const float to = h2 > rise + 1 && h2 < sunset - 1 && w.storm < 0.4f && w.wind < 1.9f ? 1.f : 0.f;
            if (umbrellaOpen_ < 0 || std::fabs(hour - lastHour_) > 0.05) umbrellaOpen_ = to;
            umbrellaOpen_ += std::clamp(to - umbrellaOpen_, -dt / 180, dt / 180), lastHour_ = hour;
        }
        if (crowd_) {
            std::array<float, 5> since{};
            const auto due = prayer::times(utc.wYear, utc.wMonth, utc.wDay);
            for (size_t i = 0; i < 5; i++) since[i] = float(std::remainder(hour - due[i], 24.0) * 60);
            const SYSTEMTIME there = Choice::local(utc);
            crowd::State st = crowd::at(since, there.wHour + there.wMinute / 60.f, there.wDayOfWeek == 5, byHand, now);
            const float bad = min(1.f, 0.6f * w.rain + 0.9f * w.dust);
            if (!st.rows) st.fill *= 1 - 0.35f * bad;
            crowd_->step(dt, st, w.rain > 0.2f ? 0.42f : 0.24f * s.sun * (1 - w.cloud) * ease(28, 48, way[1]));  // umbrellas against rain and strong sun
        }
        p.crowd2 = {std::sin(turn), data_.height, max(0.f, mosque - 1), wet_}, p.flag = data_.flag;
        g_.write(pb_.Get(), &place_, sizeof place_);
        // where something of this size stands on the screen
        auto onScreen = [&](float x, float y, float z, float wide, float tall, bool away) {
            const float r = away ? x : x - 0.10f - ex, f = away ? y : y + 1.50f - ey, u = away ? z : z - 1.42f - ez;  // from the eye: right, forward, up
            const float s = away ? std::sin(tilt) : -std::sin(room), c = away ? std::cos(tilt) : std::cos(room), along = f * c + u * s, high = -f * s + u * c;
            const float w = (away ? data_.half : hw) * 1920 / 2048, h = w * 9 / 16, up = away ? data_.shift : 0;
            return F4{0.5f + 0.5f * r / along / w, 0.5f - 0.5f * (high / along - up) / h, 0.5f * wide / along / w, 0.5f * tall / along / h};
        };
        if (data_.fireTall > 0) fireAt_ = onScreen(data_.fireX, data_.fireY, data_.fireZ, data_.fireWide, data_.fireTall, data_.fireFar > 0);
        if (data_.steamZ > 0) steamAt_ = onScreen(data_.steamX, data_.steamY, data_.steamZ, 0.085f, 0.115f, false);
    }
    float wet_ = 0;
    bool first_ = true;
    static float smoothOut(float b) { return 1 - ease(1.0f, 1.4f, b); }
    float phase() const { return sky::moonPhase(utc.wYear, utc.wMonth, utc.wDay, utc.wHour + utc.wMinute / 60.0); }
    float fullness() const { const float p = phase(); return 0.5f - 0.5f * std::cos(p * 2 * kPi); }
};

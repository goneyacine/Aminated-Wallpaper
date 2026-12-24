// The laptop on the desk: a terminal in which Claude Code works. Everything it shows comes from data/terminal.txt, never from the user's files.
#pragma once
#include <windows.h>

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <deque>
#include <filesystem>
#include <fstream>
#include <random>
#include <string>
#include <vector>

class Terminal {
public:
    static constexpr int kW = 1024, kH = 604, kRow = 38, kLeft = 18, kRows = 13;
    bool flashing = false;  // the program on the board is being replaced: its lights flicker

    explicit Terminal(const std::filesystem::path& script) {
        std::ifstream in(script);
        for (std::string s; std::getline(in, s);) {
            while (!s.empty() && (s.back() == '\r' || s.back() == '\n')) s.pop_back();
            if (!s.empty() && s[0] != '#') script_.push_back(s);
        }
        BITMAPINFO b{};
        b.bmiHeader = {sizeof(BITMAPINFOHEADER), kW, -kH, 1, 32, BI_RGB, 0, 0, 0, 0, 0};
        dc_ = CreateCompatibleDC(nullptr);
        bitmap_ = CreateDIBSection(dc_, &b, DIB_RGB_COLORS, reinterpret_cast<void**>(&px_), nullptr, 0);
        SelectObject(dc_, bitmap_);
        for (int i = 0; i < 2; i++) font_[i] = CreateFontW(-33, 0, 0, 0, i ? FW_BOLD : FW_NORMAL, FALSE, FALSE, FALSE, DEFAULT_CHARSET, OUT_TT_PRECIS, CLIP_DEFAULT_PRECIS, ANTIALIASED_QUALITY, FIXED_PITCH | FF_MODERN, L"Consolas");
        SetBkMode(dc_, TRANSPARENT);
    }
    ~Terminal() { DeleteDC(dc_), DeleteObject(bitmap_), DeleteObject(font_[0]), DeleteObject(font_[1]); }
    Terminal(const Terminal&) = delete;
    Terminal& operator=(const Terminal&) = delete;

    // True when the picture has changed. `seconds` runs steadily.
    bool step(float dt) {
        time_ += dt;
        if (script_.empty()) return false;
        wait_ -= dt;
        for (int guard = 0; wait_ <= 0 && guard < 40; guard++) advance();
        const int beat = int(time_ * 10);
        if (!dirty_ && beat == beat_) return false;
        const bool blink = int(time_ * 1.8f) != int((time_ - dt) * 1.8f) || !spin_.empty();
        beat_ = beat;
        if (!dirty_ && !blink) return false;
        paint(), dirty_ = false;
        return true;
    }
    const uint32_t* pixels() const { GdiFlush(); return px_; }
    // For pictures and tests: jump ahead as if it had worked this long.
    void skip(double seconds) { for (double t = 0; t < seconds; t += 0.05) step(0.05f); }

private:
    struct Line { char kind; std::wstring text; int number; };
    std::vector<std::string> script_;
    std::deque<Line> lines_;
    std::wstring input_, spin_;   // what is typed below, and the line that says it is thinking
    std::wstring rest_;           // letters still to be typed
    bool typingInput_ = false, dirty_ = true;
    size_t next_ = 0;
    int number_ = 1, beat_ = -1;
    float wait_ = 0.5f, time_ = 0, spinStart_ = 0;
    std::mt19937 rng_{11};
    HDC dc_ = nullptr;
    HBITMAP bitmap_ = nullptr;
    HFONT font_[2]{};
    uint32_t* px_ = nullptr;

    float random(float a, float b) { return std::uniform_real_distribution<float>(a, b)(rng_); }
    static std::wstring wide(const std::string& s) {
        std::wstring w(size_t(MultiByteToWideChar(CP_UTF8, 0, s.data(), int(s.size()), nullptr, 0)), 0);
        MultiByteToWideChar(CP_UTF8, 0, s.data(), int(s.size()), w.data(), int(w.size()));
        return w;
    }
    void push(char kind, std::wstring text, int number = 0) {
        lines_.push_back({kind, std::move(text), number});
        while (lines_.size() > size_t(kRows)) lines_.pop_front();
        dirty_ = true;
    }
    void advance() {
        if (!rest_.empty()) {  // letters appear in small bursts, code faster than a hand
            const size_t n = typingInput_ ? 1 : std::min<size_t>(rest_.size(), size_t(random(1, 5)));
            (typingInput_ ? input_ : lines_.back().text) += rest_.substr(0, n);
            rest_.erase(0, n);
            wait_ += typingInput_ ? random(0.03f, 0.13f) : random(0.02f, 0.07f);
            if (rest_.empty()) wait_ += typingInput_ ? 0.7f : random(0.03f, 0.16f);
            dirty_ = true;
            return;
        }
        if (typingInput_) { push('>', input_), input_.clear(), typingInput_ = false, wait_ += 0.4f; return; }
        spin_.clear();
        const std::string s = script_[next_];
        next_ = (next_ + 1) % script_.size();
        const std::wstring text = s.size() > 2 ? wide(s.substr(2)) : L"";
        switch (s[0]) {
            case '>': typingInput_ = true, rest_ = text, wait_ += 0.5f; break;                      // what the user asks
            case '*': push('*', L""), rest_ = text; break;                                          // what Claude says
            case '=': push('=', text), wait_ += random(0.5f, 1.2f); break;                          // a tool is used
            case '|': push('|', text), wait_ += random(0.10f, 0.35f); break;                        // its result
            case '@': number_ = _wtoi(text.c_str()); break;                                         // next line number
            case ' ': case '+': case '-': push(s[0], L"", number_), number_ += s[0] != '-', rest_ = text; if (text.empty()) wait_ += 0.05f; break;
            case '~': { size_t used = 0; const float seconds = std::stof(s.substr(2), &used); spin_ = wide(s.substr(std::min(s.size(), 3 + used))), spinStart_ = time_, wait_ += seconds; dirty_ = true; break; }
            case '!': flashing = text == L"flash"; break;
            case '.': wait_ += text.empty() ? 1.f : std::stof(s.substr(2)); break;
            case '_': push(' ', L"", 0), lines_.back().kind = '_'; break;                           // empty line
            case 'x': lines_.clear(), dirty_ = true, wait_ += 0.6f; break;
            default: break;
        }
    }
    void write(int x, int row, const std::wstring& s, COLORREF c, bool bold = false) {
        SelectObject(dc_, font_[bold]), SetTextColor(dc_, RGB(GetBValue(c), GetGValue(c), GetRValue(c)));  // the picture is read as red, green, blue
        TextOutW(dc_, kLeft + x, 64 + row * kRow, s.c_str(), int(s.size()));
    }
    void fill(int x0, int y0, int x1, int y1, COLORREF c) {
        const RECT r{x0, y0, x1, y1};
        HBRUSH b = CreateSolidBrush(RGB(GetBValue(c), GetGValue(c), GetRValue(c)));
        FillRect(dc_, &r, b), DeleteObject(b);
    }
    void paint() {
        constexpr COLORREF kPaper = RGB(24, 21, 20), kText = RGB(232, 226, 216), kSoft = RGB(150, 142, 132), kClay = RGB(230, 126, 88), kGreen = RGB(126, 206, 128), kRed = RGB(236, 118, 112), kBlue = RGB(136, 186, 240);
        fill(0, 0, kW, kH, kPaper), fill(0, 0, kW, 46, RGB(38, 34, 32));
        for (int i = 0; i < 3; i++) fill(20 + i * 30, 16, 34 + i * 30, 30, (i == 0 ? RGB(236, 106, 94) : i == 1 ? RGB(244, 191, 79) : RGB(98, 197, 84)));
        SelectObject(dc_, font_[1]), SetTextColor(dc_, RGB(88, 126, 230)), TextOutW(dc_, 130, 4, L"\u273B Claude Code", 13);
        int row = 0;
        for (const Line& l : lines_) {
            const int y = 64 + row * kRow;
            if (l.kind == '+') fill(0, y, kW, y + kRow, RGB(30, 58, 36));
            if (l.kind == '-') fill(0, y, kW, y + kRow, RGB(72, 32, 32));
            switch (l.kind) {
                case '>': fill(0, y, kW, y + kRow, RGB(52, 47, 44)), write(0, row, L"> " + l.text, kText, true); break;
                case '*': write(0, row, L"\u25CF", kText), write(36, row, l.text, kText); break;
                case '=': write(0, row, L"\u25CF", kGreen), write(36, row, l.text, kText, true); break;
                case '|': write(36, row, L"\u2514 " + l.text, kSoft); break;
                case '_': break;
                default: {
                    wchar_t n[12];
                    swprintf(n, 12, L"%4d %c", l.number, l.kind);
                    write(0, row, n, l.kind == '+' ? kGreen : l.kind == '-' ? kRed : kSoft), write(118, row, l.text, l.kind == ' ' ? kSoft : kText);
                }
            }
            row++;
        }
        if (!spin_.empty()) {
            static const wchar_t* kStar[6] = {L"\u00B7", L"\u2722", L"\u2733", L"\u2736", L"\u273B", L"\u273D"};
            const int k = int(time_ * 7) % 10;
            wchar_t n[80];
            swprintf(n, 80, L"%ls\u2026 (%ds)", spin_.c_str(), int(time_ - spinStart_));
            fill(0, kH - 84, kW, kH - 46, kPaper);
            SelectObject(dc_, font_[1]), SetTextColor(dc_, RGB(GetBValue(kClay), GetGValue(kClay), GetRValue(kClay)));
            TextOutW(dc_, kLeft, kH - 84, kStar[k < 6 ? k : 10 - k], 1), TextOutW(dc_, kLeft + 36, kH - 84, n, lstrlenW(n));
        }
        fill(0, kH - 46, kW, kH - 44, RGB(96, 88, 82)), fill(0, kH - 44, kW, kH, kPaper);
        const std::wstring in = L"> " + input_;
        SelectObject(dc_, font_[0]), SetTextColor(dc_, RGB(GetBValue(kText), GetGValue(kText), GetRValue(kText)));
        TextOutW(dc_, kLeft, kH - 42, in.c_str(), int(in.size()));
        if (int(time_ * 1.8f) % 2 == 0 || typingInput_) { SIZE s; GetTextExtentPoint32W(dc_, in.c_str(), int(in.size()), &s); fill(kLeft + s.cx + 1, kH - 38, kLeft + s.cx + 17, kH - 6, kBlue); }
    }
};

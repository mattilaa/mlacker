#include "alpha_voice.h"

#include "base/source/fstreamer.h"
#include "pluginterfaces/vst/ivstevents.h"
#include "pluginterfaces/vst/ivstmidicontrollers.h"
#include "pluginterfaces/vst/ivstparameterchanges.h"
#include "public.sdk/source/main/pluginfactory.h"
#include "public.sdk/source/vst/vstsinglecomponenteffect.h"

#include <atomic>

using namespace Steinberg;
using namespace Steinberg::Vst;

namespace mla_alpha
{

const FUID kProcessorUID(0x4D6C6141, 0x6C706861, 0x4A554E32, 0x20261130);
constexpr uint32 kStateMagic = 0x41414C4D; // MLAA
constexpr uint32 kStateVersion = 2;

enum ParameterId : ParamID
{
    kPreset = 100,
    kOutput,
    kBrightness,
    kResonance,
    kPwm,
    kPitchEnvelope,
    kAttack,
    kRelease,
    kChorus,
    kBend,
    kWheel,
    kSustain,
    kGlide,
    kEnd
};

// Bend, wheel and sustain are transient MIDI performance controls. The
// state stores every other control in ID order. Version 1 had no Glide.
constexpr std::array<ParamID, 10> kSaved{
    kPreset,        kOutput, kBrightness, kResonance, kPwm,
    kPitchEnvelope, kAttack, kRelease,    kChorus,    kGlide};
constexpr std::array<double, kEnd - kPreset> kDefaults{
    0., .75, .5, .5, .5, .5, .5, .5, .5, .5, 0., 0., 0.};
constexpr int kMaxHeld = 16;

constexpr bool isSaved(ParamID id)
{
    return id < kBend || id == kGlide;
}

class Alpha final : public SingleComponentEffect, public IMidiMapping
{
public:
    DEFINE_INTERFACES
    DEF_INTERFACE(IMidiMapping)
    END_DEFINE_INTERFACES(SingleComponentEffect)
    REFCOUNT_METHODS(SingleComponentEffect)

    Alpha()
    {
        for(size_t i = 0; i < kDefaults.size(); ++i)
            saved_[i].store(kDefaults[i], std::memory_order_relaxed);
    }

    static FUnknown* createInstance(void*)
    {
        return static_cast<IComponent*>(new Alpha);
    }

    tresult PLUGIN_API initialize(FUnknown* context) override
    {
        const auto result = SingleComponentEffect::initialize(context);
        if(result != kResultOk)
            return result;

        addAudioOutput(STR16("Stereo Out"), SpeakerArr::kStereo);
        addEventInput(STR16("MIDI In"), 16);

        auto* presets = new ProgramList(STR16("Preset"), kPreset, kRootUnitId);
        for(const auto& patch : kPatches)
            presets->addProgram(patch.name);
        addProgramList(presets);
        addUnit(new Unit(STR16("Mla Alpha"), kRootUnitId, kNoParentUnitId,
                         kPreset));
        parameters.addParameter(presets->getParameter());

        addControl(STR16("Output"), kOutput);
        addControl(STR16("Brightness"), kBrightness);
        addControl(STR16("Resonance Trim"), kResonance);
        addControl(STR16("PWM Trim"), kPwm);
        addControl(STR16("Pitch Envelope Trim"), kPitchEnvelope);
        addControl(STR16("Attack Trim"), kAttack);
        addControl(STR16("Release Trim"), kRelease);
        addControl(STR16("Chorus Mix Trim"), kChorus);
        addControl(STR16("Pitch Bend"), kBend);
        addControl(STR16("Mod Wheel"), kWheel);
        addControl(STR16("Sustain Pedal"), kSustain, 1);
        addControl(STR16("Glide"), kGlide);
        return kResultOk;
    }

    tresult PLUGIN_API getMidiControllerAssignment(int32 bus, int16 channel,
                                                   CtrlNumber cc,
                                                   ParamID& id) override
    {
        if(bus != 0 || channel < 0 || channel >= 16)
            return kResultFalse;
        switch(cc)
        {
        case kPitchBend:
            id = kBend;
            break;
        case kCtrlModWheel:
            id = kWheel;
            break;
        case kCtrlPortaTime:
            id = kGlide;
            break;
        case kCtrlVolume:
            id = kOutput;
            break;
        case kCtrlSustainOnOff:
            id = kSustain;
            break;
        case 71:
            id = kResonance;
            break;
        case 72:
            id = kRelease;
            break;
        case 73:
            id = kAttack;
            break;
        case 74:
            id = kBrightness;
            break;
        case 93:
            id = kChorus;
            break;
        default:
            return kResultFalse;
        }
        return kResultOk;
    }

    tresult PLUGIN_API setBusArrangements(SpeakerArrangement* inputs,
                                          int32 numIns,
                                          SpeakerArrangement* outputs,
                                          int32 numOuts) override
    {
        if(numIns != 0 || numOuts != 1 || !outputs ||
           outputs[0] != SpeakerArr::kStereo)
            return kResultFalse;
        return SingleComponentEffect::setBusArrangements(inputs, numIns,
                                                         outputs, numOuts);
    }

    tresult PLUGIN_API setupProcessing(ProcessSetup& setup) override
    {
        if(!std::isfinite(setup.sampleRate) || setup.sampleRate < 8000. ||
           setup.sampleRate > 384000.)
            return kResultFalse;
        const auto result = SingleComponentEffect::setupProcessing(setup);
        if(result == kResultOk)
            rate_ = static_cast<float>(setup.sampleRate);
        return result;
    }

    tresult PLUGIN_API setActive(TBool state) override
    {
        reset();
        return SingleComponentEffect::setActive(state);
    }

    tresult PLUGIN_API setProcessing(TBool state) override
    {
        if(!state)
            reset();
        return kResultOk;
    }

    uint32 PLUGIN_API getTailSamples() override
    {
        return static_cast<uint32>((kMaxRelease + .02f) * rate_);
    }

    tresult PLUGIN_API process(ProcessData& data) override
    {
        if(data.symbolicSampleSize != kSample32)
            return kResultFalse;

        if(restorePending_.exchange(false, std::memory_order_acquire))
            for(const auto id : kSaved)
                controls_[id - kPreset] = static_cast<float>(
                    saved_[id - kPreset].load(std::memory_order_relaxed));

        const int count = collect(data);
        float *left = nullptr, *right = nullptr;
        if(data.numOutputs > 0 && data.outputs &&
           data.outputs[0].numChannels >= 2 && data.outputs[0].channelBuffers32)
        {
            auto& out = data.outputs[0];
            left = out.channelBuffers32[0];
            right = out.channelBuffers32[1];
            out.silenceFlags = 0;
        }

        int32 cursor = 0;
        for(int i = 0; i < count; ++i)
        {
            const auto& item = items_[i];
            const int32 next = std::clamp(item.offset, cursor, data.numSamples);
            if(left && right)
                render(left, right, cursor, next);
            cursor = next;
            if(item.kind == Item::Parameter)
                change(item.parameter, item.value);
            else if(item.kind == Item::NoteOn)
                noteOn(item);
            else
                noteOff(item);
        }
        if(left && right)
            render(left, right, cursor, data.numSamples);
        return kResultOk;
    }

    tresult PLUGIN_API setComponentState(IBStream* state) override
    {
        return setState(state);
    }

    tresult PLUGIN_API setState(IBStream* state) override
    {
        if(!state)
            return kResultFalse;
        IBStreamer stream(state, kLittleEndian);
        uint32 magic = 0, version = 0;
        if(!stream.readInt32u(magic) || magic != kStateMagic ||
           !stream.readInt32u(version) || version < 1 ||
           version > kStateVersion)
            return kResultFalse;
        const size_t count = version == 1 ? kSaved.size() - 1 : kSaved.size();
        std::array<double, kSaved.size()> values;
        for(size_t i = 0; i < kSaved.size(); ++i)
            values[i] = kDefaults[kSaved[i] - kPreset];
        for(size_t i = 0; i < count; ++i)
        {
            if(!stream.readDouble(values[i]) || !std::isfinite(values[i]))
                return kResultFalse;
            values[i] = std::clamp(values[i], 0., 1.);
        }
        for(size_t i = 0; i < kSaved.size(); ++i)
        {
            saved_[kSaved[i] - kPreset].store(values[i],
                                              std::memory_order_relaxed);
            setParamNormalized(kSaved[i], values[i]);
        }
        restorePending_.store(true, std::memory_order_release);
        return kResultOk;
    }

    tresult PLUGIN_API getState(IBStream* state) override
    {
        if(!state)
            return kResultFalse;
        IBStreamer stream(state, kLittleEndian);
        if(!stream.writeInt32u(kStateMagic) ||
           !stream.writeInt32u(kStateVersion))
            return kResultFalse;
        for(const auto id : kSaved)
            if(!stream.writeDouble(
                   saved_[id - kPreset].load(std::memory_order_relaxed)))
                return kResultFalse;
        return kResultOk;
    }

private:
    struct Item
    {
        enum Kind
        {
            Parameter,
            NoteOff,
            NoteOn
        };
        int32 offset = 0;
        int order = 0;
        Kind kind = Parameter;
        ParamID parameter = kPreset;
        double value = 0.;
        int pitch = 0, channel = 0, id = -1;
    };

    std::array<Item, 4096> items_{};
    std::array<std::atomic<double>, kDefaults.size()> saved_{};
    std::array<float, kDefaults.size()> controls_{};
    std::atomic<bool> restorePending_{false};
    std::array<Voice, kVoices> voices_{};
    Chorus chorus_;
    uint64_t age_ = 0;
    // Mono legato mode: held keys, newest last, and when the voice let go.
    std::array<int, kMaxHeld> held_{};
    int heldCount_ = 0;
    int64_t clock_ = 0, releasedAt_ = -1, retriggeredAt_ = -1;
    int retriggered_ = -1;
    float rate_ = 44100.f;
    float lfoPhase_ = 0.f;

    void addControl(const TChar* name, ParamID id, int32 steps = 0)
    {
        parameters.addParameter(name, nullptr, steps, kDefaults[id - kPreset],
                                ParameterInfo::kCanAutomate, id);
    }

    float control(ParamID id) const
    {
        return controls_[id - kPreset];
    }
    float trim(ParamID id) const
    {
        return control(id) - .5f;
    }

    const Patch& patch() const
    {
        const int index =
            static_cast<int>(std::lround(control(kPreset) * (kPatchCount - 1)));
        return kPatches[index];
    }

    void reset()
    {
        voices_.fill(Voice{});
        chorus_.reset();
        lfoPhase_ = 0.f;
        age_ = 0;
        heldCount_ = 0;
        clock_ = 0;
        releasedAt_ = -1;
        retriggeredAt_ = -1;
        retriggered_ = -1;
        for(size_t i = 0; i < controls_.size(); ++i)
            controls_[i] = static_cast<float>(
                isSaved(kPreset + i) ? saved_[i].load(std::memory_order_relaxed)
                                     : kDefaults[i]);
    }

    void change(ParamID id, double input)
    {
        const auto value = std::clamp(input, 0., 1.);
        controls_[id - kPreset] = static_cast<float>(value);
        if(isSaved(id))
            saved_[id - kPreset].store(value, std::memory_order_relaxed);
        if(id == kSustain && value < .5)
            for(auto& voice : voices_)
                if(voice.active() && !voice.held &&
                   voice.env.stage != Envelope::Release)
                    voice.env.enter(Envelope::Release);
    }

    int collect(const ProcessData& data)
    {
        int count = 0;
        // Reserve space for note-offs before collecting automation.
        if(auto* events = data.inputEvents)
            for(int32 i = 0; i < events->getEventCount() &&
                             count < static_cast<int>(items_.size());
                ++i)
            {
                Event event{};
                if(events->getEvent(i, event) != kResultOk)
                    continue;
                Item item{};
                if(event.type == Event::kNoteOnEvent &&
                   std::isfinite(event.noteOn.velocity))
                {
                    item.kind = event.noteOn.velocity > 0.f ? Item::NoteOn
                                                            : Item::NoteOff;
                    item.pitch = event.noteOn.pitch;
                    item.channel = event.noteOn.channel;
                    item.id = event.noteOn.noteId;
                    item.value = std::clamp(event.noteOn.velocity, 0.f, 1.f);
                }
                else if(event.type == Event::kNoteOffEvent)
                {
                    item.kind = Item::NoteOff;
                    item.pitch = event.noteOff.pitch;
                    item.channel = event.noteOff.channel;
                    item.id = event.noteOff.noteId;
                }
                else
                    continue;
                if(event.busIndex != 0 || item.pitch < 0 || item.pitch > 127 ||
                   item.channel < 0 || item.channel >= 16)
                    continue;
                item.offset = event.sampleOffset;
                item.order = count;
                items_[count++] = item;
            }
        if(auto* changes = data.inputParameterChanges)
            for(int32 i = 0; i < changes->getParameterCount(); ++i)
            {
                auto* queue = changes->getParameterData(i);
                if(!queue || queue->getParameterId() < kPreset ||
                   queue->getParameterId() >= kEnd)
                    continue;
                for(int32 p = 0; p < queue->getPointCount() &&
                                 count < static_cast<int>(items_.size());
                    ++p)
                {
                    Item item{};
                    if(queue->getPoint(p, item.offset, item.value) !=
                           kResultOk ||
                       !std::isfinite(item.value))
                        continue;
                    item.parameter = queue->getParameterId();
                    item.order = count;
                    items_[count++] = item;
                }
            }
        std::sort(items_.begin(), items_.begin() + count,
                  [](const Item& a, const Item& b)
                  {
                      if(a.offset != b.offset)
                          return a.offset < b.offset;
                      if((a.kind == Item::Parameter) !=
                         (b.kind == Item::Parameter))
                          return a.kind == Item::Parameter;
                      return a.order < b.order;
                  });
        return count;
    }

    bool mono() const
    {
        return control(kGlide) > 0.f;
    }

    void release(int pitch)
    {
        auto* end = held_.begin() + heldCount_;
        heldCount_ = static_cast<int>(std::remove(held_.begin(), end, pitch) -
                                      held_.begin());
    }

    // In mono mode, a key that arrives while the voice is held, or within
    // 5 ms of its release, glides there without restarting the envelope.
    bool legato(const Item& note)
    {
        release(note.pitch);
        if(heldCount_ == kMaxHeld)
        {
            std::move(held_.begin() + 1, held_.end(), held_.begin());
            --heldCount_;
        }
        held_[heldCount_++] = note.pitch;
        auto& voice = voices_[0];
        const bool recent =
            releasedAt_ >= 0 && clock_ - releasedAt_ <= .005f * rate_;
        if(!voice.active() || !(voice.held || recent))
            return false;
        // A repeated key strikes again. Its old note-off on the same sample
        // must not cut the new note.
        if(voice.pitch == note.pitch)
        {
            retriggered_ = voice.held ? note.pitch : -1;
            retriggeredAt_ = clock_;
            return false;
        }
        if(voice.env.stage == Envelope::Release)
            voice.env.enter(Envelope::SustainApproach);
        voice.pitch = note.pitch;
        voice.channel = note.channel;
        voice.id = note.id;
        voice.held = true;
        return true;
    }

    void noteOn(const Item& note)
    {
        if(mono() && legato(note))
            return;
        auto target = std::find_if(voices_.begin(), voices_.end(),
                                   [](const Voice& v) { return !v.active(); });
        if(mono())
            target = voices_.begin();
        else if(target == voices_.end())
            target = std::min_element(voices_.begin(), voices_.end(),
                                      [](const Voice& a, const Voice& b)
                                      {
                                          if(a.held != b.held)
                                              return !a.held;
                                          return a.age < b.age;
                                      });

        const float tail = target->last;
        *target = Voice{};
        target->stealTail = tail;
        target->pitch = note.pitch;
        target->channel = note.channel;
        target->id = note.id;
        target->velocity = static_cast<float>(note.value);
        target->note = static_cast<float>(note.pitch);
        target->patch = &patch();
        target->held = true;
        target->age = ++age_;
        target->start(static_cast<uint32_t>(age_) * 2654435761u,
                      static_cast<int>(target - voices_.begin()));
    }

    void noteOff(const Item& note)
    {
        if(mono())
        {
            if(note.pitch == retriggered_ && clock_ == retriggeredAt_)
                return;
            release(note.pitch);
            auto& voice = voices_[0];
            if(!voice.held || voice.pitch != note.pitch)
                return;
            // Glide back to the newest key still held.
            if(heldCount_ > 0)
            {
                voice.pitch = held_[heldCount_ - 1];
                return;
            }
            voice.held = false;
            releasedAt_ = clock_;
            if(control(kSustain) < .5f)
                voice.env.enter(Envelope::Release);
            return;
        }
        Voice* match = nullptr;
        for(auto& voice : voices_)
        {
            if(!voice.held || voice.channel != note.channel ||
               voice.pitch != note.pitch)
                continue;
            if(note.id >= 0 && voice.id >= 0 && voice.id != note.id)
                continue;
            if(!match || voice.age < match->age)
                match = &voice;
        }
        if(match)
        {
            match->held = false;
            if(control(kSustain) < .5f)
                match->env.enter(Envelope::Release);
        }
    }

    void render(float* left, float* right, int32 first, int32 end)
    {
        const float bend = trim(kBend) * 4.f;
        const float wheel = control(kWheel) * 1.4f;
        const float brightness = trim(kBrightness) * 8.f;
        const float resonance = trim(kResonance);
        const float pwm = trim(kPwm) * .48f;
        const float pitchEnvelope = trim(kPitchEnvelope) * 24.f;
        const float attack = std::exp2(trim(kAttack) * 6.f);
        const float release = std::exp2(trim(kRelease) * 6.f);
        const auto& selected = patch();
        const float mix =
            std::clamp(selected.chorus + trim(kChorus) * 2.f, 0.f, 1.f);
        const float output = control(kOutput) * .29f;
        // Glide sets a 5 ms to 0.6 s time constant for the pitch to follow.
        const float glideTime = .005f + .6f * control(kGlide) * control(kGlide);
        const float glide =
            mono() ? 1.f - std::exp(-1.f / (glideTime * rate_)) : 1.f;
        for(auto& voice : voices_)
            voice.glide = glide;

        for(int32 i = first; i < end; ++i)
        {
            float mono = 0.f;
            lfoPhase_ = wrap(lfoPhase_ + selected.lfoHz / rate_);
            const float lfo = triangle(lfoPhase_);
            for(auto& voice : voices_)
                mono +=
                    voice.tick(rate_, bend, wheel, lfo, brightness, resonance,
                               pwm, pitchEnvelope, attack, release);
            const auto stereo =
                chorus_.tick(mono, rate_, selected.chorusHz, mix);
            left[i] = std::tanh(stereo[0] * output);
            right[i] = std::tanh(stereo[1] * output);
            ++clock_;
        }
    }
};

} // namespace mla_alpha

BEGIN_FACTORY_DEF("MLang", "https://github.com/mattilaa/mlacker",
                  "mailto:devnull@example.invalid")
DEF_CLASS2(INLINE_UID_FROM_FUID(mla_alpha::kProcessorUID),
           PClassInfo::kManyInstances, kVstAudioEffectClass, "Mla Alpha", 0,
           PlugType::kInstrumentSynth, "0.1.0", kVstVersionString,
           mla_alpha::Alpha::createInstance)
END_FACTORY

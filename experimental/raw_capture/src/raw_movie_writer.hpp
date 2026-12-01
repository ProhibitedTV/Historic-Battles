#pragma once
#include <godot_cpp/classes/movie_writer.hpp>
#include <godot_cpp/classes/image.hpp>
#include <godot_cpp/classes/file_access.hpp>
#include <godot_cpp/classes/audio_server.hpp>
#include <godot_cpp/core/class_db.hpp>
#include <godot_cpp/variant/packed_string_array.hpp>

namespace godot {
// Experimental, video-only writer. Do not enable in the production engine.
class RawMovieWriter : public MovieWriter {
    GDCLASS(RawMovieWriter, MovieWriter)
    Ref<FileAccess> output;
    String path;
    Vector2i dimensions;
    uint32_t rate = 0;
    uint64_t frames = 0;
    bool failed = false;
protected:
    static void _bind_methods() {}
public:
    bool _handles_file(const String &file) const override;
    // Virtual on 4.7; ordinary member on earlier bindings.
    PackedStringArray _get_supported_extensions() const { PackedStringArray extensions; extensions.append("hbrgba"); return extensions; }
    uint32_t _get_audio_mix_rate() const override { return 48000; }
    AudioServer::SpeakerMode _get_audio_speaker_mode() const override { return AudioServer::SPEAKER_MODE_STEREO; }
    Error _write_begin(const Vector2i &movie_size, uint32_t fps, const String &base_path) override;
    Error _write_frame(const Ref<Image> &frame_image, const void *audio_frame_block) override;
    void _write_end() override;
};
}

#include "raw_movie_writer.hpp"
#include <cstdlib>
#include <godot_cpp/variant/utility_functions.hpp>
#include <godot_cpp/classes/engine.hpp>
#include <godot_cpp/godot.hpp>

using namespace godot;

bool RawMovieWriter::_handles_file(const String &file) const {
    return file.get_extension().to_lower() == "hbrgba";
}

Error RawMovieWriter::_write_begin(const Vector2i &movie_size, uint32_t fps, const String &base_path) {
    if (output.is_valid() || movie_size.x <= 0 || movie_size.y <= 0 || movie_size.x > 8192 || movie_size.y > 8192 || fps != 30) return ERR_INVALID_PARAMETER;
    path = base_path;
    if (path.get_extension().to_lower() != "hbrgba") path += ".hbrgba";
    if (FileAccess::file_exists(path) || FileAccess::file_exists(path + ".complete")) return ERR_ALREADY_EXISTS;
    dimensions = movie_size;
    rate = fps;
    frames = 0;
    failed = false;
    output = FileAccess::open(path, FileAccess::WRITE);
    if (output.is_null()) return FileAccess::get_open_error();
    // Fixed little-endian header: magic, width, height, fps, bytes/pixel.
    output->set_big_endian(false);
    output->store_buffer(String("HBRGBA01").to_utf8_buffer());
    output->store_32(dimensions.x);
    output->store_32(dimensions.y);
    output->store_32(rate);
    output->store_32(4);
    if (output->get_error() != OK) { failed = true; return ERR_FILE_CANT_WRITE; }
    return OK;
}

Error RawMovieWriter::_write_frame(const Ref<Image> &frame_image, const void *audio_frame_block) {
    (void)audio_frame_block; // Mastered narration/music is external. No captured audio is claimed.
    if (failed || output.is_null() || frame_image.is_null() || frame_image->get_size() != dimensions) { failed = true; return ERR_INVALID_DATA; }
    Ref<Image> image = Image::create_from_data(dimensions.x, dimensions.y, false, frame_image->get_format(), frame_image->get_data());
    if (image.is_null() || image->is_compressed() || image->has_mipmaps()) { failed = true; return ERR_INVALID_DATA; }
    const auto format = image->get_format();
    if (format != Image::FORMAT_RGB8 && format != Image::FORMAT_RGBA8) { failed = true; return ERR_INVALID_DATA; }
    if (format == Image::FORMAT_RGB8) image->convert(Image::FORMAT_RGBA8);
    PackedByteArray pixels = image->get_data();
    if (pixels.size() != int64_t(dimensions.x) * dimensions.y * 4) { failed = true; return ERR_INVALID_DATA; }
    output->store_buffer(pixels);
    if (output->get_error() != OK) { failed = true; return ERR_FILE_CANT_WRITE; }
    ++frames;
    return OK;
}

void RawMovieWriter::_write_end() {
    if (output.is_null()) return;
    output->flush();
    if (output->get_error() != OK) failed = true;
    output->close();
    output.unref();
    if (failed || frames == 0) { UtilityFunctions::push_error("Raw capture incomplete; no completion marker"); return; }
    Ref<FileAccess> receipt = FileAccess::open(path + ".complete", FileAccess::WRITE);
    if (receipt.is_null()) { UtilityFunctions::push_error("Raw completion marker failed"); return; }
    receipt->store_line(String::num_uint64(frames));
    receipt->flush();
    if (receipt->get_error() != OK) UtilityFunctions::push_error("Raw completion marker write failed");
    receipt->close();
}

// The engine registry borrows a raw pointer. This prototype is loaded only in
// an isolated capture fixture. Registration timing/ownership must be tested.
static RawMovieWriter *writer = nullptr;
static void initialize(ModuleInitializationLevel level) {
    if (level != MODULE_INITIALIZATION_LEVEL_SERVERS) return;
    GDREGISTER_CLASS(RawMovieWriter);
    // Register only in an explicitly commissioned capture process, never in editor import.
    const char *enabled = std::getenv("HB_RAW_CAPTURE_RUN");
    if (!enabled || enabled[0] != '1' || enabled[1] != '\0') return;
    writer = memnew(RawMovieWriter);
    MovieWriter::add_writer(writer);
}
static void terminate(ModuleInitializationLevel level) {
    if (level != MODULE_INITIALIZATION_LEVEL_SERVERS) return;
    // Godot 4.4.1 Main::cleanup ends capture before SERVERS extension teardown.
    // The registry does not delete custom writers. No live reload is permitted.
    if (writer) memdelete(writer);
    writer = nullptr;
}
extern "C" GDExtensionBool GDE_EXPORT hb_raw_capture_init(GDExtensionInterfaceGetProcAddress address, GDExtensionClassLibraryPtr library, GDExtensionInitialization *initialization) {
    GDExtensionBinding::InitObject init(address, library, initialization);
    init.register_initializer(initialize);
    init.register_terminator(terminate);
    init.set_minimum_library_initialization_level(MODULE_INITIALIZATION_LEVEL_SERVERS);
    return init.init();
}

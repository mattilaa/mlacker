cmake_minimum_required(VERSION 3.15.0)

project(MlaAlpha VERSION 0.1.0 DESCRIPTION "Mla Alpha VST3 synthesizer")

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

# The suite builds one SDK for all plug-ins. Standalone builds provide their own.
if(NOT TARGET sdk)
    if(NOT DEFINED VST3_SDK_ROOT)
        message(FATAL_ERROR "Set VST3_SDK_ROOT to the fetched Steinberg VST3 SDK.")
    endif()
    set(SMTG_CREATE_PLUGIN_LINK OFF CACHE BOOL "" FORCE)
    set(SMTG_RUN_VST_VALIDATOR OFF CACHE BOOL "" FORCE)
    set(SMTG_ADD_VST3_UTILITIES ON CACHE BOOL "" FORCE)
    set(SMTG_ENABLE_VST3_HOSTING_EXAMPLES OFF CACHE BOOL "" FORCE)
    set(SMTG_ENABLE_VST3_PLUGIN_EXAMPLES OFF CACHE BOOL "" FORCE)
    set(SMTG_ENABLE_VSTGUI_SUPPORT OFF CACHE BOOL "" FORCE)
    set(SMTG_DISABLE_CODE_SIGNING ON CACHE BOOL "" FORCE)
    set(SMTG_BUILD_UNIVERSAL_BINARY OFF CACHE BOOL "" FORCE)
    add_subdirectory("${VST3_SDK_ROOT}" "${PROJECT_BINARY_DIR}/vst3sdk")
    smtg_enable_vst3_sdk()
endif()

smtg_add_vst3plugin(MlaAlpha
    "${VST3_SDK_ROOT}/public.sdk/source/vst/vstsinglecomponenteffect.cpp"
    src/plugin.cpp
    src/alpha_voice.h
)
target_link_libraries(MlaAlpha PRIVATE sdk)
smtg_target_set_bundle(MlaAlpha
    BUNDLE_IDENTIFIER org.mlang.MlaAlpha
    COMPANY_NAME MLang
)

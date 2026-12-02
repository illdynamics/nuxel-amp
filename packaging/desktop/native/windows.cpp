#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <roapi.h>
#include <systemmediatransportcontrolsinterop.h>
#include <winrt/Windows.Foundation.h>
#include <winrt/Windows.Media.h>
#include <chrono>
#include <string_view>
#include <cwchar>
#include "events.h"
using namespace winrt;
using namespace winrt::Windows::Media;
using namespace winrt::Windows::Foundation;
#define EXPORT extern "C" __declspec(dllexport)
static SystemMediaTransportControls smtc{nullptr};
static event_token button{}, seek{};
static bool button_added=false,seek_added=false,ro_initialized=false;
static HWND app_window=nullptr;
static BOOL CALLBACK find_window(HWND w,LPARAM p){ DWORD pid=0;GetWindowThreadProcessId(w,&pid);wchar_t title[128]{};GetWindowTextW(w,title,128);if(pid==GetCurrentProcessId() && IsWindowVisible(w) && wcscmp(title,L"Nuxel Amp")==0){*reinterpret_cast<HWND*>(p)=w;return FALSE;}return TRUE; }
EXPORT void amp_close();
EXPORT int amp_init(){try {
    HRESULT hr=RoInitialize(RO_INIT_SINGLETHREADED); if(SUCCEEDED(hr)) ro_initialized=true; else if(hr!=RPC_E_CHANGED_MODE) check_hresult(hr);
    EnumWindows(find_window,reinterpret_cast<LPARAM>(&app_window));if(!app_window) {amp_close();return 0;}
    auto interop=get_activation_factory<SystemMediaTransportControls,ISystemMediaTransportControlsInterop>();
    check_hresult(interop->GetForWindow(app_window,guid_of<SystemMediaTransportControls>(),put_abi(smtc)));
    enable_events(true);
    button=smtc.ButtonPressed([](auto const&,auto const& args){switch(args.Button()){
        case SystemMediaTransportControlsButton::Play:enqueue(1);break;case SystemMediaTransportControlsButton::Pause:enqueue(2);break;case SystemMediaTransportControlsButton::Stop:enqueue(4);break;case SystemMediaTransportControlsButton::Next:enqueue(5);break;case SystemMediaTransportControlsButton::Previous:enqueue(6);break;default:break;}});button_added=true;
    seek=smtc.PlaybackPositionChangeRequested([](auto const&,auto const& args){enqueue(7,std::chrono::duration<double>(args.RequestedPlaybackPosition()).count());});seek_added=true;
    smtc.IsEnabled(true);return 1;
} catch(...) {amp_close();return 0;}}
static hstring utf8(const char* s){return to_hstring(std::string_view(s?s:""));}
EXPORT int amp_update(int state,const char* title,const char* artist,const char* album,double duration,double position,int flags){try{
    if(!smtc)return 0;
    smtc.IsPlayEnabled(flags&1);smtc.IsPauseEnabled(flags&2);smtc.IsStopEnabled(state!=0);smtc.IsNextEnabled(flags&4);smtc.IsPreviousEnabled(flags&8);
    auto updater=smtc.DisplayUpdater();updater.Type(MediaPlaybackType::Music);auto music=updater.MusicProperties();music.Title(utf8(title));music.Artist(utf8(artist));music.AlbumTitle(utf8(album));updater.Update();
    smtc.PlaybackStatus(state==1?MediaPlaybackStatus::Playing:state==2?MediaPlaybackStatus::Paused:MediaPlaybackStatus::Stopped);
    auto ts=[](double s){return std::chrono::duration_cast<TimeSpan>(std::chrono::duration<double>(s));};
    SystemMediaTransportControlsTimelineProperties t;t.StartTime(ts(0));t.MinSeekTime(ts(0));t.EndTime(ts(duration));t.MaxSeekTime(ts(duration));t.Position(ts(position));smtc.UpdateTimelineProperties(t);return 1;
}catch(...){return 0;}}
EXPORT int amp_poll(double* value){return pop_event(value);}
EXPORT int amp_inhibit(int on){return SetThreadExecutionState(on?(ES_CONTINUOUS|ES_SYSTEM_REQUIRED):ES_CONTINUOUS)!=0;}
EXPORT void amp_close(){enable_events(false);amp_inhibit(0);if(smtc){try{if(button_added)smtc.ButtonPressed(button);}catch(...){}try{if(seek_added)smtc.PlaybackPositionChangeRequested(seek);}catch(...){}try{smtc.IsEnabled(false);smtc.DisplayUpdater().ClearAll();smtc.DisplayUpdater().Update();}catch(...){}smtc=nullptr;}button_added=seek_added=false;app_window=nullptr;if(ro_initialized){RoUninitialize();ro_initialized=false;}}

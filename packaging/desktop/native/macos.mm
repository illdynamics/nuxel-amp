#import <Foundation/Foundation.h>
#import <MediaPlayer/MediaPlayer.h>
#import <IOKit/pwr_mgt/IOPMLib.h>
#include "events.h"
#define EXPORT extern "C" __attribute__((visibility("default")))
static NSMutableArray* registrations;
static IOPMAssertionID assertion_id=kIOPMNullAssertionID;
static NSString* str(const char* s){return [NSString stringWithUTF8String:s?s:""] ?: @"";}
static void register_command(MPRemoteCommand* cmd,int code){
    id token=[cmd addTargetWithHandler:^MPRemoteCommandHandlerStatus(MPRemoteCommandEvent* e){
        double value=0;if(code==7){if(![e isKindOfClass:[MPChangePlaybackPositionCommandEvent class]])return MPRemoteCommandHandlerStatusCommandFailed;value=((MPChangePlaybackPositionCommandEvent*)e).positionTime;}enqueue(code,value);return MPRemoteCommandHandlerStatusSuccess;
    }];[registrations addObject:@[cmd,token]];
}
EXPORT int amp_init(){@autoreleasepool { @try{
    registrations=[NSMutableArray new];enable_events(true);MPRemoteCommandCenter* c=[MPRemoteCommandCenter sharedCommandCenter];
    register_command(c.playCommand,1);register_command(c.pauseCommand,2);register_command(c.togglePlayPauseCommand,3);register_command(c.stopCommand,4);register_command(c.nextTrackCommand,5);register_command(c.previousTrackCommand,6);register_command(c.changePlaybackPositionCommand,7);return 1;
} @catch(NSException* e){NSLog(@"Nuxel Amp MediaPlayer init: %@",e);return 0;} }}
EXPORT int amp_update(int state,const char* title,const char* artist,const char* album,double duration,double position,int flags){@autoreleasepool { @try{
    MPRemoteCommandCenter* c=[MPRemoteCommandCenter sharedCommandCenter];c.playCommand.enabled=flags&1;c.pauseCommand.enabled=flags&2;c.togglePlayPauseCommand.enabled=(flags&3)!=0;c.stopCommand.enabled=state!=0;c.nextTrackCommand.enabled=(flags&4)!=0;c.previousTrackCommand.enabled=(flags&8)!=0;c.changePlaybackPositionCommand.enabled=(flags&16)!=0;
    MPNowPlayingInfoCenter* center=[MPNowPlayingInfoCenter defaultCenter];center.nowPlayingInfo=@{MPMediaItemPropertyTitle:str(title),MPMediaItemPropertyArtist:str(artist),MPMediaItemPropertyAlbumTitle:str(album),MPMediaItemPropertyPlaybackDuration:@(duration),MPNowPlayingInfoPropertyElapsedPlaybackTime:@(position),MPNowPlayingInfoPropertyPlaybackRate:@(state==1?1.0:0.0)};
    center.playbackState=state==1?MPNowPlayingPlaybackStatePlaying:state==2?MPNowPlayingPlaybackStatePaused:MPNowPlayingPlaybackStateStopped;return 1;
} @catch(NSException* e){return 0;} }}
EXPORT int amp_poll(double* value){return pop_event(value);}
EXPORT int amp_inhibit(int on){if(on && assertion_id==kIOPMNullAssertionID){return IOPMAssertionCreateWithName(kIOPMAssertionTypePreventUserIdleSystemSleep,kIOPMAssertionLevelOn,CFSTR("Nuxel Amp playback"),&assertion_id)==kIOReturnSuccess;}if(!on && assertion_id!=kIOPMNullAssertionID){if(IOPMAssertionRelease(assertion_id)!=kIOReturnSuccess)return 0;assertion_id=kIOPMNullAssertionID;}return 1;}
EXPORT void amp_close(){@autoreleasepool {enable_events(false);amp_inhibit(0);@try {for(NSArray* p in registrations){MPRemoteCommand* c=p[0];[c removeTarget:p[1]];c.enabled=NO;}registrations=nil;MPNowPlayingInfoCenter* c=[MPNowPlayingInfoCenter defaultCenter];c.playbackState=MPNowPlayingPlaybackStateStopped;c.nowPlayingInfo=nil;}@catch(NSException* e){} }}

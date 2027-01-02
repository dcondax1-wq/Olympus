// Lab only (tests/mac_harness/looks_lab.sh): a pretend MacBook screen, a wallpaper, a window that covers everything, and what the screens show.
#import <AppKit/AppKit.h>
@interface CGVirtualDisplayMode : NSObject
- (instancetype)initWithWidth:(NSUInteger)w height:(NSUInteger)h refreshRate:(double)r;
@end
@interface CGVirtualDisplaySettings : NSObject
@property(nonatomic) unsigned int hiDPI; @property(retain, nonatomic) NSArray *modes;
@end
@interface CGVirtualDisplayDescriptor : NSObject
@property(retain, nonatomic) NSString *name; @property(nonatomic) unsigned int maxPixelsHigh, maxPixelsWide, productID, serialNum, vendorID; @property(nonatomic) CGSize sizeInMillimeters;
- (void)setDispatchQueue:(dispatch_queue_t)q;
@end
@interface CGVirtualDisplay : NSObject
@property(readonly, nonatomic) unsigned int displayID;
- (instancetype)initWithDescriptor:(CGVirtualDisplayDescriptor *)d; - (BOOL)applySettings:(CGVirtualDisplaySettings *)s;
@end
static void wait_(double s) { [[NSRunLoop mainRunLoop] runUntilDate:[NSDate dateWithTimeIntervalSinceNow:s]]; }
int main(int c, char **v) { @autoreleasepool {
  setvbuf(stdout, 0, _IOLBF, 0); NSString *w = c > 1 ? @(v[1]) : @""; [NSApplication sharedApplication];
  if ([w isEqual:@"modes"]) { CFArrayRef a = CGDisplayCopyAllDisplayModes(CGMainDisplayID(), 0); for (CFIndex i = 0; i < CFArrayGetCount(a); i++) { CGDisplayModeRef m = (CGDisplayModeRef)CFArrayGetValueAtIndex(a, i); printf("%zux%zu ", CGDisplayModeGetWidth(m), CGDisplayModeGetHeight(m)); } printf("\n"); }
  if ([w isEqual:@"mode"]) { CFArrayRef a = CGDisplayCopyAllDisplayModes(CGMainDisplayID(), 0); for (CFIndex i = 0; i < CFArrayGetCount(a); i++) { CGDisplayModeRef m = (CGDisplayModeRef)CFArrayGetValueAtIndex(a, i); if ((int)CGDisplayModeGetWidth(m) == atoi(v[2]) && (int)CGDisplayModeGetHeight(m) == atoi(v[3])) { printf("mode set: %d\n", CGDisplaySetDisplayMode(CGMainDisplayID(), m, 0)); break; } } }
  if ([w isEqual:@"virtual"]) {
    int W = atoi(v[2]), H = atoi(v[3]); CGDirectDisplayID was = CGMainDisplayID(); CGVirtualDisplayDescriptor *d = [NSClassFromString(@"CGVirtualDisplayDescriptor") new]; if (!d) { printf("no virtual display here\n"); return 1; }
    [d setDispatchQueue:dispatch_get_main_queue()]; d.name = @"Lab"; d.maxPixelsWide = W * 2; d.maxPixelsHigh = H * 2; d.sizeInMillimeters = CGSizeMake(302, 196); d.productID = 0x1234; d.vendorID = 0x3456; d.serialNum = 1;
    CGVirtualDisplay *x = [[NSClassFromString(@"CGVirtualDisplay") alloc] initWithDescriptor:d]; CGVirtualDisplaySettings *s = [NSClassFromString(@"CGVirtualDisplaySettings") new]; s.hiDPI = 1; s.modes = @[[[NSClassFromString(@"CGVirtualDisplayMode") alloc] initWithWidth:W height:H refreshRate:60]];
    printf("virtual display %u settings %d\n", x.displayID, [x applySettings:s]); wait_(2);
    if (c > 5 && !strcmp(v[5], "main")) { CGDisplayConfigRef k; CGBeginDisplayConfiguration(&k); CGConfigureDisplayOrigin(k, x.displayID, 0, 0); CGConfigureDisplayOrigin(k, was, W, 0); printf("made main: %d\n", CGCompleteDisplayConfiguration(k, kCGConfigureForSession)); }
    wait_(atof(v[4])); }
  if ([w isEqual:@"wall"]) { for (NSScreen *s in NSScreen.screens) { NSError *e = nil; printf("wall set %d\n", [NSWorkspace.sharedWorkspace setDesktopImageURL:[NSURL fileURLWithPath:@(v[2])] forScreen:s options:@{} error:&e]); } wait_(1); }
  if ([w isEqual:@"now"]) { for (NSScreen *s in NSScreen.screens) printf("screen %.0fx%.0f at %.0f,%.0f scale %.0f free space %s wall %s\n", s.frame.size.width, s.frame.size.height, s.frame.origin.x, s.frame.origin.y, s.backingScaleFactor, NSStringFromRect(s.visibleFrame).UTF8String, [NSWorkspace.sharedWorkspace desktopImageURLForScreen:s].path.UTF8String); }
  if ([w isEqual:@"cover"]) { [NSApp setActivationPolicy:NSApplicationActivationPolicyRegular]; NSMutableArray *all = [NSMutableArray new]; for (NSScreen *s in NSScreen.screens) { NSWindow *n = [[NSWindow alloc] initWithContentRect:s.visibleFrame styleMask:NSWindowStyleMaskTitled | NSWindowStyleMaskResizable backing:NSBackingStoreBuffered defer:NO]; n.title = @"A maximized window"; [n setFrame:s.visibleFrame display:YES]; [n orderFrontRegardless]; [all addObject:n]; } [NSApp activateIgnoringOtherApps:YES]; NSEvent *e; NSDate *end = [NSDate dateWithTimeIntervalSinceNow:atof(v[2])]; while ((e = [NSApp nextEventMatchingMask:NSEventMaskAny untilDate:end inMode:NSDefaultRunLoopMode dequeue:YES])) [NSApp sendEvent:e]; }
  if ([w isEqual:@"listen"]) { [NSDistributedNotificationCenter.defaultCenter addObserverForName:nil object:nil queue:nil usingBlock:^(NSNotification *n) { NSString *d = [NSString stringWithFormat:@"%@ | %@ | %@", n.name, n.object, n.userInfo]; printf("heard %s\n", [[d stringByReplacingOccurrencesOfString:@"\n" withString:@" "] substringToIndex:MIN(d.length, 260)].UTF8String); }]; wait_(atof(v[2])); }
  if ([w isEqual:@"post"]) { for (int i = 2; i < c; i++) [NSDistributedNotificationCenter.defaultCenter postNotificationName:@(v[i]) object:nil userInfo:nil deliverImmediately:YES]; wait_(0.3); }
} return 0; }

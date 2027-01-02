// Lab only (tests/mac_harness/looks_lab.sh): a pretend MacBook screen, a wallpaper, a window that covers everything, and what the screens show.
#import <AppKit/AppKit.h>
#import <objc/runtime.h>
#import <dlfcn.h>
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
@interface NSObject (Sls) + (id)fetchCurrentIconAppearanceConfiguration; - (void)save; @end
static void show_(id k) { for (NSString *s in @[@"iconAppearanceTheme", @"iconTintColorName", @"otherIconTintColor", @"appearanceTheme"]) { NSMethodSignature *m = [k methodSignatureForSelector:NSSelectorFromString(s)]; if (!m) { printf("%s=? ", s.UTF8String); continue; } const char *t = m.methodReturnType; void *r = 0; NSInvocation *i = [NSInvocation invocationWithMethodSignature:m]; i.selector = NSSelectorFromString(s); [i invokeWithTarget:k]; [i getReturnValue:&r]; if (*t == '@' || *t == '^') printf("%s(%s)=%s ", s.UTF8String, t, r ? [(__bridge id)r description].UTF8String : "nil"); else printf("%s(%s)=%ld ", s.UTF8String, t, (long)r); } printf("\n"); }
static void pref_(NSString *k, id v) { CFPreferencesSetValue((__bridge CFStringRef)k, (__bridge CFPropertyListRef)v, kCFPreferencesAnyApplication, kCFPreferencesCurrentUser, kCFPreferencesAnyHost); CFPreferencesSynchronize(kCFPreferencesAnyApplication, kCFPreferencesCurrentUser, kCFPreferencesAnyHost); }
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
    if (c > 5 && !strcmp(v[5], "alone")) {          // the only screen, as on a MacBook; kill -USR1 makes it two
      CGDisplayConfigRef k; CGBeginDisplayConfiguration(&k); CGConfigureDisplayOrigin(k, x.displayID, 0, 0); CGConfigureDisplayOrigin(k, was, W, 0); CGCompleteDisplayConfiguration(k, kCGConfigureForSession); wait_(1);
      CGBeginDisplayConfiguration(&k); CGConfigureDisplayMirrorOfDisplay(k, was, x.displayID); printf("alone: %d\n", CGCompleteDisplayConfiguration(k, kCGConfigureForSession)); signal(SIGUSR1, SIG_IGN);
      static dispatch_source_t u; u = dispatch_source_create(DISPATCH_SOURCE_TYPE_SIGNAL, SIGUSR1, 0, dispatch_get_main_queue()); dispatch_source_set_event_handler(u, ^{ CGDisplayConfigRef z; CGBeginDisplayConfiguration(&z); CGConfigureDisplayMirrorOfDisplay(z, was, kCGNullDirectDisplay); CGConfigureDisplayOrigin(z, x.displayID, 0, 0); CGConfigureDisplayOrigin(z, was, W, 0); printf("two: %d\n", CGCompleteDisplayConfiguration(z, kCGConfigureForSession)); }); dispatch_resume(u); }
    wait_(atof(v[4])); }
  if ([w isEqual:@"wall"]) { for (NSScreen *s in NSScreen.screens) { NSError *e = nil; printf("wall set %d\n", [NSWorkspace.sharedWorkspace setDesktopImageURL:[NSURL fileURLWithPath:@(v[2])] forScreen:s options:@{} error:&e]); } wait_(1); }
  if ([w isEqual:@"now"]) { for (NSScreen *s in NSScreen.screens) printf("screen %.0fx%.0f at %.0f,%.0f scale %.0f free space %s wall %s\n", s.frame.size.width, s.frame.size.height, s.frame.origin.x, s.frame.origin.y, s.backingScaleFactor, NSStringFromRect(s.visibleFrame).UTF8String, [NSWorkspace.sharedWorkspace desktopImageURLForScreen:s].path.UTF8String); }
  if ([w isEqual:@"cover"]) { [NSApp setActivationPolicy:NSApplicationActivationPolicyRegular]; NSMutableArray *all = [NSMutableArray new]; for (NSScreen *s in NSScreen.screens) { NSWindow *n = [[NSWindow alloc] initWithContentRect:s.visibleFrame styleMask:NSWindowStyleMaskTitled | NSWindowStyleMaskResizable backing:NSBackingStoreBuffered defer:NO]; n.title = @"A maximized window"; [n setFrame:s.visibleFrame display:YES]; [n orderFrontRegardless]; [all addObject:n]; } [NSApp activateIgnoringOtherApps:YES]; NSEvent *e; NSDate *end = [NSDate dateWithTimeIntervalSinceNow:atof(v[2])]; while ((e = [NSApp nextEventMatchingMask:NSEventMaskAny untilDate:end inMode:NSDefaultRunLoopMode dequeue:YES])) [NSApp sendEvent:e]; }
  if ([w isEqual:@"listen"]) { [NSDistributedNotificationCenter.defaultCenter addObserverForName:nil object:nil queue:nil usingBlock:^(NSNotification *n) { NSString *d = [NSString stringWithFormat:@"%@ | %@ | %@", n.name, n.object, n.userInfo]; printf("heard %s\n", [[d stringByReplacingOccurrencesOfString:@"\n" withString:@" "] substringToIndex:MIN(d.length, 260)].UTF8String); }]; wait_(atof(v[2])); }
  if ([w isEqual:@"icon"]) { Class k = NSClassFromString(@"SLSIconAppearanceConfiguration"); NSString *a = @(v[2]); if (!k) { printf("no such class\n"); return 1; }
    if ([a isEqual:@"dump"]) { for (int z = 0; z < 2; z++) { unsigned n = 0; Method *m = class_copyMethodList(z ? object_getClass(k) : k, &n); for (unsigned i = 0; i < n; i++) printf("%s%s %s\n", z ? "+" : "-", sel_getName(method_getName(m[i])), method_getTypeEncoding(m[i])); } show_([k fetchCurrentIconAppearanceConfiguration]); }
    if ([a isEqual:@"map"]) for (NSString *t in @[@"RegularAutomatic", @"RegularLight", @"RegularDark", @"ClearAutomatic", @"ClearLight", @"ClearDark", @"TintedAutomatic", @"TintedLight", @"TintedDark"]) { pref_(@"AppleIconAppearanceTheme", t); printf("%s: ", t.UTF8String); show_([k fetchCurrentIconAppearanceConfiguration]); }
    if ([a isEqual:@"save"]) { pref_(@"AppleIconAppearanceTheme", @(v[3])); pref_(@"AppleIconAppearanceTintColor", c > 4 ? @"Other" : nil); pref_(@"AppleIconAppearanceCustomTintColor", c > 4 ? @(v[4]) : nil); id x = [k fetchCurrentIconAppearanceConfiguration]; show_(x); [x save]; wait_(0.5); } }
  if ([w isEqual:@"clear"]) { void *l = dlopen("/System/Library/PrivateFrameworks/UniversalAccess.framework/UniversalAccess", RTLD_NOW); printf("reduce transparency is %d\n", NSWorkspace.sharedWorkspace.accessibilityDisplayShouldReduceTransparency);
    for (NSString *n in @[@"UAReduceTransparencySetEnabled", @"_UAReduceTransparencySetEnabled", @"UASetReduceTransparencyEnabled", @"UAEnhancedBackgroundContrastSetEnabled"]) { void (*f)(BOOL) = (void (*)(BOOL))dlsym(l ?: RTLD_DEFAULT, n.UTF8String); printf("%s %s\n", n.UTF8String, f ? "found" : "-"); if (f) f(NO); } wait_(1); printf("reduce transparency is %d\n", NSWorkspace.sharedWorkspace.accessibilityDisplayShouldReduceTransparency); }
  if ([w isEqual:@"dark"]) { void (*f)(BOOL) = (void (*)(BOOL))dlsym(RTLD_DEFAULT, "SLSSetAppearanceThemeLegacy"); if (!f) f = (void (*)(BOOL))dlsym(dlopen("/System/Library/PrivateFrameworks/SkyLight.framework/SkyLight", RTLD_NOW), "SLSSetAppearanceThemeLegacy"); printf("dark switch %s\n", f ? "found" : "missing"); if (f) f(atoi(v[2])); wait_(0.5); }
  if ([w isEqual:@"post"]) { for (int i = 2; i < c; i++) [NSDistributedNotificationCenter.defaultCenter postNotificationName:@(v[i]) object:nil userInfo:nil deliverImmediately:YES]; wait_(0.3); }
} return 0; }

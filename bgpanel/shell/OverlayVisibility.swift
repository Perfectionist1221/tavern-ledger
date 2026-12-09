// 浮层"该不该显示"的判断。不依赖 AppKit，单独编译成一个模块，供 Panel 和自测程序共用。

/// 炉石的应用标识（NSRunningApplication.bundleIdentifier）。
public let hearthstoneBundleID = "unity.Blizzard Entertainment.Hearthstone"

/// 炉石离开前台后，浮层还保留多少秒（点一下菜单栏之类的短暂切换不让浮层闪一下）。
public let hideGraceSeconds = 1.5

/// 浮层此刻是否应当显示。
/// - manuallyHidden：用户用 Control+Option+B 手动隐藏了浮层；优先于其他一切条件。
/// - hearthstoneInFront：炉石是前台应用。
/// - secondsSinceHearthstoneLeft：炉石已离开前台多少秒（炉石在前台时不看）。
/// - alwaysShow：--always-show，不看前台应用。
public func overlayShouldShow(manuallyHidden: Bool, hearthstoneInFront: Bool,
                              secondsSinceHearthstoneLeft: Double, alwaysShow: Bool) -> Bool {
    if manuallyHidden { return false }
    if alwaysShow || hearthstoneInFront { return true }
    return secondsSinceHearthstoneLeft < hideGraceSeconds
}

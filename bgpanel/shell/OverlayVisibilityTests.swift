// overlayShouldShow 的自测。运行：bash shell/build.sh && shell/build/OverlayVisibilityTests
import Foundation
import OverlayVisibility

var failures = 0

func expect(_ got: Bool, _ want: Bool, _ name: String) {
    if got == want {
        print("通过：\(name)")
    } else {
        print("失败：\(name)（得到 \(got)，应为 \(want)）")
        failures += 1
    }
}

func show(hidden: Bool = false, front: Bool, away: Double = 0, always: Bool = false) -> Bool {
    overlayShouldShow(manuallyHidden: hidden, hearthstoneInFront: front,
                      secondsSinceHearthstoneLeft: away, alwaysShow: always)
}

expect(show(front: true), true, "炉石在前台：显示")
expect(show(front: false, away: 0), true, "炉石刚离开前台：先不隐藏")
expect(show(front: false, away: 1.49), true, "离开不满 1.5 秒：仍显示")
expect(show(front: false, away: 1.5), false, "离开满 1.5 秒：隐藏")
expect(show(front: false, away: 60), false, "离开很久：隐藏")
expect(show(hidden: true, front: true), false, "手动隐藏：炉石回到前台也不显示")
expect(show(hidden: true, front: false, away: 0), false, "手动隐藏：宽限期内也不显示")
expect(show(hidden: true, front: true, always: true), false, "手动隐藏优先于 --always-show")
expect(show(front: false, away: 60, always: true), true, "--always-show：不看前台应用")
expect(hearthstoneBundleID == "unity.Blizzard Entertainment.Hearthstone", true, "炉石标识")

if failures > 0 {
    print("\(failures) 项失败")
    exit(1)
}
print("全部通过")

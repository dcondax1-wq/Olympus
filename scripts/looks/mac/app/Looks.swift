// The five looks for the Mac, number by number from the finished design (page.css, the "#mac" parts, drawn at 1512 x 982).
import AppKit

/// Where the films and pictures come from: ONE setting. OLY_LOOKS (a web address or a local folder) goes before it.
let filesBase = "https://raw.githubusercontent.com/dcondax1-wq/Olympus/looks-files/"
/// What the widgets read, every 15 minutes, read only.
let wordsBase = "https://raw.githubusercontent.com/dcondax1-wq/Olympus/pc/"
/// The look a fresh install starts with.
let firstLook = "blackout"
/// The design shows the payout on the PC only. true = on the Mac too.
let showPay = false

let appID = "io.github.dcondax1-wq.olympus-looks", appName = "Olympus Looks"

func rgb(_ r: CGFloat, _ g: CGFloat, _ b: CGFloat, _ a: CGFloat = 1) -> CGColor { CGColor(srgbRed: r / 255, green: g / 255, blue: b / 255, alpha: a) }
func white(_ a: CGFloat) -> CGColor { rgb(255, 255, 255, a) }

struct Face { let file: String; var axes: [String: Double] = [:] }
func inter(_ w: Double) -> Face { Face(file: "Inter", axes: ["wght": w, "opsz": 14]) }

struct Words {                       // one kind of text, as in the style sheet
    let face: Face, size: CGFloat
    var track: CGFloat = 0           // letter spacing, in points
    var color: CGColor = white(1)
    var line: CGFloat? = nil         // line height; nil = the font's own
    var glow: (CGColor, CGFloat)? = nil
}

enum Across { case left(CGFloat), right(CGFloat), middle, film(CGFloat) }      // film = a place in the picture (Summit: the peak must meet the numbers)

struct Glass {                       // the widget card
    let from: CGColor, to: CGColor, edge: CGColor
    var top: CGColor? = white(0.20), shade: CGColor = rgb(0, 0, 0, 0.40)
    var radius: CGFloat = 24, cut: CGFloat = 0
    var small = inter(400), bold = inter(600), big = inter(600), bigSize: CGFloat = 22, strut: CGFloat = 16
    var fromTop: CGFloat? = nil, right: CGFloat = 34
}

struct Look {
    let id: String, name: String, say: String, accent: CGColor
    let time: Words, day: Words, dayGap: CGFloat      // dayGap under 0: the day stands above the numbers
    let top: CGFloat, across: Across
    let glass: Glass
    let iconStyle: String, iconTint: String?          // Apple's own icon style (macOS 26 and later)
    let accentNumber: Int, highlight: String
}

let looks: [Look] = [
    Look(id: "blackout", name: "Blackout", say: "Black metal, red light. Silver logos.", accent: rgb(255, 48, 64),
         time: Words(face: inter(200), size: 150, track: -6.75, line: 129), day: Words(face: inter(500), size: 22, line: 26.4), dayGap: 16, top: 76, across: .right(46),
         glass: Glass(from: rgb(40, 34, 40, 0.56), to: rgb(10, 8, 12, 0.62), edge: white(0.13), fromTop: 276, right: 40),
         iconStyle: "TintedDark", iconTint: "0.800000 0.800000 0.840000 1.000000", accentNumber: 0, highlight: "1.000000 0.733333 0.721569 Red"),
    Look(id: "horizon", name: "Horizon", say: "A black hole, turning. Violet logos.", accent: rgb(167, 107, 255),
         time: Words(face: Face(file: "Michroma-Regular"), size: 72, track: 4.32), day: Words(face: Face(file: "Michroma-Regular"), size: 14, track: 1.96, color: rgb(217, 201, 255)), dayGap: 4, top: 72, across: .middle,
         glass: Glass(from: rgb(38, 20, 74, 0.42), to: rgb(8, 4, 18, 0.60), edge: white(0.13)),
         iconStyle: "TintedDark", iconTint: "0.635294 0.392157 1.000000 1.000000", accentNumber: 5, highlight: "0.968627 0.831373 1.000000 Purple"),
    Look(id: "reactor", name: "Reactor", say: "The arc reactor. Blue logos.", accent: rgb(67, 170, 255),
         time: Words(face: Face(file: "Rajdhani-Regular"), size: 132, track: -1.32, color: rgb(223, 242, 255), line: 113.52, glow: (rgb(40, 140, 255, 0.75), 40)),
         day: Words(face: Face(file: "Rajdhani-Medium"), size: 22, track: 0.66, color: rgb(143, 206, 255), line: 26.4), dayGap: 16, top: 78, across: .right(40),
         glass: Glass(from: rgb(10, 36, 74, 0.46), to: rgb(3, 10, 22, 0.58), edge: rgb(90, 180, 255, 0.34), top: nil, shade: rgb(0, 0, 0, 0), radius: 4, cut: 22,
                      small: Face(file: "Rajdhani-Regular"), bold: Face(file: "Rajdhani-SemiBold"), big: Face(file: "Rajdhani-Medium"), bigSize: 27, strut: 17, fromTop: 270),
         iconStyle: "TintedDark", iconTint: "0.262745 0.666667 1.000000 1.000000", accentNumber: 4, highlight: "0.698039 0.843137 1.000000 Blue"),
    Look(id: "summit", name: "Summit", say: "Your mountain above the clouds. Clear glass.", accent: rgb(143, 193, 255),
         time: Words(face: inter(600), size: 300, track: -15, color: rgb(244, 249, 255), line: 258), day: Words(face: inter(500), size: 22, color: rgb(233, 242, 255), line: 26.4), dayGap: -46, top: 170, across: .film(0.5674),
         glass: Glass(from: rgb(190, 215, 255, 0.20), to: rgb(120, 150, 200, 0.12), edge: white(0.26), top: white(0.50), shade: rgb(0, 10, 30, 0.35)),
         iconStyle: "ClearDark", iconTint: nil, accentNumber: 4, highlight: "0.698039 0.843137 1.000000 Blue"),
    Look(id: "neon", name: "Market", say: "Candles climbing a peak of light. Each app in its own color.", accent: rgb(255, 79, 154),
         time: Words(face: Face(file: "SpaceGrotesk", axes: ["wght": 300]), size: 150, track: -6.75, line: 129), day: Words(face: Face(file: "SpaceGrotesk", axes: ["wght": 500]), size: 22, line: 26.4), dayGap: 16, top: 80, across: .left(70),
         glass: Glass(from: rgb(40, 24, 54, 0.50), to: rgb(10, 8, 18, 0.60), edge: white(0.13), fromTop: 70),
         iconStyle: "RegularDark", iconTint: nil, accentNumber: 6, highlight: "1.000000 0.749020 0.823529 Pink"),
]
func look(_ id: String) -> Look { looks.first { $0.id == id } ?? looks.first { $0.id == firstLook }! }

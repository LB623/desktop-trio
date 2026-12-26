import Foundation

/// Only for a confirmed home/blink silhouette hit. Pass the integer 2× source
/// pixel, unmirrored with the atlas offset restored, minus the first eye anchor.
/// Positive y points down. New artwork must pass Tests/check_helmet.py first.
enum Helmet {
    // Each signed byte is the exclusive bottom of a one-pixel column. Rebuilt
    // from all current costumes and idle frames. Stop before the first mixed
    // colour, moving pupil or non-shell pixel, including Xiaoman's fringe.
    private static let first = -66
    private static let rim: [Int8] = [
         22,  22,  24,  26,  27,  27,  27,  27,  27,  26,  26,  25,
         25,  24,  24,  21,  21,  19,  19,  18,  18,  16,  16,  14,
         14,  13,  13,  11,  11,  10,  10,   8,   8,   7,   7,   6,
          6,   4,   4,   3,   3,   1,   1,   0,   0,  -2,  -2,  -3,
         -3,  -4,  -4,  -5,  -9,  -9,  -9,  -9,  -9,  -9,  -9,  -9,
         -9, -10, -10, -10, -10, -11, -11, -12, -12, -13, -13, -14,
        -14, -14, -14, -14, -14, -14, -14, -15, -15, -15, -15, -15,
        -15, -15, -15, -16, -16, -16, -16, -16, -16, -16, -16, -16,
        -16, -17, -17, -17, -17, -17, -17, -17, -17, -17, -17, -17,
        -17, -36, -36, -36, -36, -15, -15, -12, -12, -10, -10,  -6,
         -6,  -4,  -4,  -4,  -4,  -5,  -5,  -6,  -6,  -8,  -8, -13
    ]

    static func contains(x:CGFloat,y:CGFloat)->Bool {
        let column=x-CGFloat(first)
        guard column>=0, column<CGFloat(rim.count) else { return false }
        return y<CGFloat(rim[Int(column)])
    }
}

import Foundation
import Vision
import AppKit

// faces2 <img...> — πλήρης εικόνα + 3x3 πλακίδια (0.38 της διάστασης), για μικρά πρόσωπα.
// Έξοδος: path<TAB>faces<TAB>maxFacePx<TAB>humans<TAB>maxHumanPx
func detect(_ cg: CGImage) -> (Int, CGFloat, Int, CGFloat) {
    let f = VNDetectFaceRectanglesRequest()
    let h = VNDetectHumanRectanglesRequest()
    h.upperBodyOnly = false
    try? VNImageRequestHandler(cgImage: cg, options: [:]).perform([f, h])
    let faces = f.results ?? [], humans = h.results ?? []
    let mf = faces.map { $0.boundingBox.width * CGFloat(cg.width) }.max() ?? 0
    let mh = humans.map { $0.boundingBox.height * CGFloat(cg.height) }.max() ?? 0
    return (faces.count, mf, humans.count, mh)
}

for path in CommandLine.arguments.dropFirst() {
    guard let img = NSImage(contentsOfFile: path),
          let cg = img.cgImage(forProposedRect: nil, context: nil, hints: nil) else {
        print("\(path)\tERR\t0\t0\t0"); continue
    }
    let W = cg.width, H = cg.height
    var nf = 0, nh = 0
    var mf: CGFloat = 0, mh: CGFloat = 0

    let (a, b, c, d) = detect(cg)
    nf += a; nh += c; mf = max(mf, b); mh = max(mh, d)

    let ow = Int(Double(W) * 0.38), oh = Int(Double(H) * 0.38)
    let xs = [0, Int(Double(W) * 0.31), W - ow]
    let ys = [0, Int(Double(H) * 0.31), H - oh]
    for ox in xs {
        for oy in ys {
            guard let crop = cg.cropping(to: CGRect(x: ox, y: oy, width: ow, height: oh)) else { continue }
            let (fa, fb, ha, hb) = detect(crop)
            nf += fa; nh += ha
            mf = max(mf, fb); mh = max(mh, hb)
        }
    }
    print("\(path)\t\(nf)\t\(Int(mf.rounded()))\t\(nh)\t\(Int(mh.rounded()))")
}

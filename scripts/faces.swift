import Foundation
import Vision
import AppKit

// Χρήση: faces <img...> → path<TAB>faces<TAB>maxFacePx<TAB>humans<TAB>maxHumanPx
for path in CommandLine.arguments.dropFirst() {
    guard let img = NSImage(contentsOfFile: path),
          let cg = img.cgImage(forProposedRect: nil, context: nil, hints: nil) else {
        print("\(path)\tERR\t0\t0\t0"); continue
    }
    let W = CGFloat(cg.width)
    let faceReq = VNDetectFaceRectanglesRequest()
    let humanReq = VNDetectHumanRectanglesRequest()
    humanReq.upperBodyOnly = false
    let handler = VNImageRequestHandler(cgImage: cg, options: [:])
    try? handler.perform([faceReq, humanReq])
    let faces = faceReq.results ?? []
    let humans = humanReq.results ?? []
    let maxFace = Int((faces.map { $0.boundingBox.width * W }.max() ?? 0).rounded())
    let maxHuman = Int((humans.map { $0.boundingBox.height * CGFloat(cg.height) }.max() ?? 0).rounded())
    print("\(path)\t\(faces.count)\t\(maxFace)\t\(humans.count)\t\(maxHuman)")
}

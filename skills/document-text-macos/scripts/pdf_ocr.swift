import AppKit
import PDFKit
import Vision

// Usage: swift pdf_ocr.swift <file.pdf> [fromPage] [toPage] [lang]
// Renders each page at 3x on white and prints the Vision OCR lines per page.
let args = CommandLine.arguments
guard args.count >= 2, let doc = PDFDocument(url: URL(fileURLWithPath: args[1])) else {
  FileHandle.standardError.write("usage: pdf_ocr <file.pdf> [from] [to] [lang]\n".data(using: .utf8)!)
  exit(1)
}
let from = args.count > 2 ? Int(args[2]) ?? 1 : 1
let to = min(args.count > 3 ? Int(args[3]) ?? doc.pageCount : doc.pageCount, doc.pageCount)
let lang = args.count > 4 ? args[4] : "vi-VT"
let scale: CGFloat = 3

for index in (from - 1)..<to {
  guard let page = doc.page(at: index) else { continue }
  let box = page.bounds(for: .mediaBox)
  let size = NSSize(width: box.width * scale, height: box.height * scale)
  let image = NSImage(size: size)
  image.lockFocus()
  NSColor.white.set()
  NSRect(origin: .zero, size: size).fill()
  let ctx = NSGraphicsContext.current!.cgContext
  ctx.scaleBy(x: scale, y: scale)
  page.draw(with: .mediaBox, to: ctx)
  image.unlockFocus()
  var rect = NSRect(origin: .zero, size: size)
  guard let cg = image.cgImage(forProposedRect: &rect, context: nil, hints: nil) else { continue }

  let request = VNRecognizeTextRequest()
  request.recognitionLevel = .accurate
  request.recognitionLanguages = [lang]
  request.usesLanguageCorrection = true
  try VNImageRequestHandler(cgImage: cg).perform([request])
  print("=== page \(index + 1)")
  for line in request.results ?? [] {
    print(line.topCandidates(1).first?.string ?? "")
  }
}

import PDFKit

// Usage: swift pdf_text.swift <file.pdf>
// Prints the text layer of each page. Empty pages mean a scan: use pdf_ocr.swift.
guard CommandLine.arguments.count >= 2,
  let doc = PDFDocument(url: URL(fileURLWithPath: CommandLine.arguments[1]))
else { exit(1) }
print("pages", doc.pageCount)
for index in 0..<doc.pageCount {
  print("=== page \(index + 1)")
  print(doc.page(at: index)?.string ?? "")
}

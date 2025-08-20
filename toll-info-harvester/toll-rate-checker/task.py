import PyPDF2

input_pdf = '/Users/ravishankartiwari/Downloads/RaviShankarTiwariResume (2).pdf'
output_pdf = '/Users/ravishankartiwari/Downloads/Ravi.pdf'

with open(input_pdf, "rb") as infile, open(output_pdf, "wb") as outfile:
    reader = PyPDF2.PdfReader(infile)
    writer = PyPDF2.PdfWriter()
    for page in reader.pages:
        # This does NOT remove embedded watermarks, only separate overlay pages
        writer.add_page(page)
    writer.write(outfile)
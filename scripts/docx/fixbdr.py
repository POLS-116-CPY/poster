"""docx writes paragraph borders as top, bottom, left, right; the schema wants top, left, bottom, right."""
import re, sys, zipfile, shutil
src = sys.argv[1]
z = zipfile.ZipFile(src); items = {n: z.read(n) for n in z.namelist()}; z.close()
xml = items['word/document.xml'].decode('utf-8')
def fix(m):
    parts = dict(re.findall(r'(<w:(top|left|bottom|right) [^>]*/>)', m.group(1))[i][::-1] for i in range(len(re.findall(r'<w:(?:top|left|bottom|right) ', m.group(1)))))
    return '<w:pBdr>' + ''.join(parts[k] for k in ('top', 'left', 'bottom', 'right') if k in parts) + '</w:pBdr>'
xml2 = re.sub(r'<w:pBdr>(.*?)</w:pBdr>', fix, xml)
items['word/document.xml'] = xml2.encode('utf-8')
with zipfile.ZipFile(src, 'w', zipfile.ZIP_DEFLATED) as out:
    for n, data in items.items():
        out.writestr(n, data)
print('pBdr fixed:', xml.count('<w:pBdr>'))

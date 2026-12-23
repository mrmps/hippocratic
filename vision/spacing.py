"""Screen adjacent raster masks at integer origins, without kerning or tracking."""
import csv
import io
import itertools
import string

from PIL import Image, ImageDraw, ImageFont
from design import design


def gaps(profile, style, size):
    buf = io.BytesIO()
    design(style,profile).save(buf)
    font = ImageFont.truetype(io.BytesIO(buf.getvalue()),size)
    masks = {}
    for char in string.ascii_uppercase+string.digits+'-':
        img = Image.new('L',(36,40))
        ImageDraw.Draw(img).text((3,28),char,fill=255,font=font,anchor='ls')
        masks[char] = [[x-3 for x in range(36) if img.getpixel((x,y))>=128] for y in range(40)]
    for a,b in itertools.product(masks,repeat=2):
        if not set('I01').intersection(a+b):
            continue
        advance = int(font.getlength(a)+0.5)
        spaces = [advance+right[0]-left[-1]-1 for left,right in zip(masks[a],masks[b]) if left and right]
        if spaces and min(spaces)<1:
            yield a+b


if __name__=='__main__':
    with open('vision/gaps.csv','w') as out:
        writer=csv.writer(out,lineterminator='\n')
        writer.writerow(['design','style','px','pairs_with_no_blank_pixel_on_at_least_one_scanline'])
        for profile,style,size in itertools.product(['Trial','Flag','Aligned'],['Regular','Bold'],range(10,25)):
            writer.writerow([profile,style,size,' '.join(gaps(profile,style,size))])

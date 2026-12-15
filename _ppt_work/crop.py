from PIL import Image
im = Image.open(r'd:\DWGC\_ppt_work\render\s04.png')
im.crop((60, 380, 700, 470)).resize((1280, 180), Image.LANCZOS).save(r'd:\DWGC\_ppt_work\render\crop_title.png')
im2 = Image.open(r'd:\DWGC\_ppt_work\render\s05.png')
im2.crop((90, 470, 420, 600)).resize((990, 390), Image.LANCZOS).save(r'd:\DWGC\_ppt_work\render\crop_card.png')

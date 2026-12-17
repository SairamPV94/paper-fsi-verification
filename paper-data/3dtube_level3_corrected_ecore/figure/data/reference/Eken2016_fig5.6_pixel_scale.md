# Pixel scale of Fig. 5.6 of the Eken (2016) thesis

Source: A. Eken, *A parallel monolithic approach for the numerical simulation of
fluid-structure interaction problems*, PhD thesis, Istanbul Technical University, 2016,
http://hdl.handle.net/11527/16640 (ITU Polen repository, PDF 421178.pdf, 15.8 MB;
Fig. 5.6 on PDF page 94, printed page 62). The thesis is copyrighted; it is not copied here.

Fig. 5.6 consists of two embedded raster images (`pdfimages -list -f 94 -l 94`):
(a) radial displacement, 1065 x 918 px; (b) axial displacement, 1065 x 923 px.
Native-resolution pixel positions of the axis frame and grid lines (columns or rows in
which more than 60 % of the pixels are dark):

| Panel | x of t = 0 / 0.02 s | Axis range (cm) | y of top / bottom frame |
|---|---|---|---|
| (a) radial | 130.5 / 1033.5 (grid every 2 ms: 217, 307, 398, ...) | 0.014 to -0.008 | 14.5 / 837 |
| (b) axial | 130.5 / 1034 (grid: 217, 308, 399, ...) | 0.01 to -0.01 | 13.5 / 836 |

Scale: 20 ms / 903 px = 0.022 ms per pixel; radial 2.2e-4 m / 822.5 px = 0.27e-6 m per
pixel; axial 2.0e-4 m / 822.5 px = 0.24e-6 m per pixel (grid spacing 75 and 82 px per
0.002 cm confirms both). The reading accuracy of the digitised curve, about +/-3e-6 m,
is therefore 11 to 12 pixels, and the five-column average of the extraction spans 0.11 ms.
The plotted curves with their markers are 11 to 14 pixels wide (vertical runs of
non-white, non-grid pixels at t = 0.4-3.1 ms, near zero displacement).

Measured 29 Nov 2026 with a short PIL script (dark-pixel counts per row and column, and
vertical run lengths of coloured pixels), on the images extracted with `pdfimages -png`.

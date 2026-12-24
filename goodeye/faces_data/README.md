# Face pattern files

These three files are OpenCV's free Haar cascade pattern files, copied unchanged from
https://github.com/opencv/opencv/tree/4.x/data/haarcascades (identical in the 3.4.0, 4.10.0 and 4.x tags).

| file | sha256 |
|---|---|
| haarcascade_frontalface_default.xml | 0f7d4527844eb514d4a4948e822da90fbb16a34a0bbbbc6adc6498747a5aafb0 |
| haarcascade_eye.xml | 71cc64fc305a355dc60067880f6fbbd43dd155bd63ee3844661a1bda34b2fd8c |
| haarcascade_smile.xml | 4ca1f304eabd0b5ae30180c81acb53e166a5867e5be17b316bd3f32cfdf87d8a |

They are plain XML number tables under the Intel License Agreement printed at the top of each file.
Good Eye reads them with its own code (goodeye/faces.py) and needs no OpenCV package. The files only
find where faces, eyes and smiles are. Nothing in Good Eye works out who anyone is, and it all runs on the device.

# Face pattern files

These three files are OpenCV's free Haar cascade pattern files, copied unchanged from
https://github.com/opencv/opencv/tree/4.x/data/haarcascades (identical in the 3.4.0, 4.10.0 and 4.x tags).

| file | sha256 |
|---|---|
| haarcascade_frontalface_default.xml | 0f7d4527844eb514d4a4948e822da90fbb16a34a0bbbbc6adc6498747a5aafb0 |
| haarcascade_eye.xml | 71cc64fc305a355dc60067880f6fbbd43dd155bd63ee3844661a1bda34b2fd8c |
| haarcascade_smile.xml | 4ca1f304eabd0b5ae30180c81acb53e166a5867e5be17b316bd3f32cfdf87d8a |

`face_detection_yunet_2026may.onnx` is YuNet, OpenCV's small face finder (MIT License, Shiqi Yu), copied
unchanged from https://github.com/opencv/opencv_zoo/tree/main/models/face_detection_yunet at commit
48b10fa505aeb51fbd127fc60a5c660040e823b7. It is 229,738 bytes with sha256
ebafce4e3c118d6554634be5c27ab333b4c047a9a8c3faf1d7cf93101c22f0f0, the fingerprint opencv_zoo publishes for it
(its Git LFS record). Good Eye checks that fingerprint before it uses the file, and the builds check it too.
OpenCV (opencv-python-headless) runs it.

The Haar files are plain XML number tables under the Intel License Agreement printed at the top of each file.
Good Eye reads them with its own code (goodeye/faces.py). The files only
find where faces, eyes and smiles are. Nothing in Good Eye works out who anyone is, and it all runs on the device.

from datetime import datetime as dt

import cv2
import numpy as np

#adds images to dictionary for stitching later based on detection confidence level
#dictionary = has ID has key and tuple - conf level and image frame as value

def add_to_stitching_dict(stitching_dict, img_id, conf_level, frame):
    if img_id not in stitching_dict or (
        stitching_dict[img_id][0] < conf_level
    ):
        #If the newly detected confidence level < current one in the dictionary, replace to have a better version 
        #only have best version of each  image based on confidence level - most confident version 
        stitching_dict[img_id] = (
            conf_level,
            frame,
        )
        print(f"Saw {img_id} with confidence level {conf_level}.")
    

#takes images stored in stitching_dict and arranges into collage named task 
def stitch_images(id_arr, stitching_dict, filename="task"):
    col_count = 0

    blank = np.zeros((320, 320, 3), np.uint8)
    cols = []
    col_cur = []

    for id in id_arr: #resize 
        _, img = stitching_dict[id]
        img = cv2.resize(img, (320, 320))
        col_cur.append(img)
        col_count += 1

        if col_count == 2:        #2 rows,respective columns
            col_count = 0
            cols.append(np.vstack(col_cur))
            col_cur.clear()
            print("Image appended to list")
    
    rem = len(col_cur)
    if rem > 0 and rem < 2:
        col_cur.append(blank) #black image to complete column of 2 images
        cols.append(np.vstack(col_cur)) #vertical stack
    canvas = np.hstack(cols) #horizontal stack


    # Save collage and save a copy
    cv2.imwrite(f"{filename}_collage_{dt.strftime(dt.now(), '%H%M%S')}.jpg", canvas)

    # Display collage
    window_name = "collage: " + filename
    cv2.imshow(window_name, canvas)
    cv2.setWindowProperty(window_name, cv2.WND_PROP_TOPMOST, 1)
    cv2.waitKey(0)
    cv2.destroyAllWindows()
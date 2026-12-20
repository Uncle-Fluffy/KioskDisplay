from fastapi import FastAPI, File, UploadFile, Form
from fastapi.responses import JSONResponse, HTMLResponse
import os
from fastapi.staticfiles import StaticFiles
from tinydb import TinyDB, Query

app = FastAPI(title="frames")

photos_per_page = 30  # Number of photos to display per page

@app.get("/test")
def test():
    return {"message": "Hello, World!"}


@app.post("/upload-photos")
def upload_photos(files: list[UploadFile] = File(...)):
    try:
        for file in files:
            with open(f"../photos/{file.filename}", "wb") as f:
                f.write(file.file.read())
            # Add entry to TinyDB with name as key and tags as value
            db.insert({"name": file.filename, "tags": []})
            # db.insert({file.filename:[]})
        return {"message": "Files uploaded successfully."}
    except Exception as e:
        return JSONResponse(content={"error": str(e)}, status_code=500)




# Mount the photos directory to serve static files
app.mount("/photos", StaticFiles(directory="../photos"), name="photos")


@app.post("/delete-photos")
def delete_photos(photo_names: list[str] = Form(...)):
    photos_dir = "../photos"
    try:
        for photo_name in photo_names:
            photo_path = os.path.join(photos_dir, photo_name)
            if os.path.exists(photo_path):
                os.remove(photo_path)
        return {"message": "Selected photos deleted successfully."}
    except Exception as e:
        return JSONResponse(content={"error": str(e)}, status_code=500)


@app.post("/duplicate-photos")
def duplicate_photos(photo_names: list[str] = Form(...)):
    photos_dir = "../photos"
    try:
        for photo_name in photo_names:
            photo_path = os.path.join(photos_dir, photo_name)
            if os.path.exists(photo_path):
                new_photo_path = os.path.join(photos_dir, f"copy_{photo_name}")
                with open(photo_path, "rb") as src, open(new_photo_path, "wb") as dst:
                    dst.write(src.read())
        return {"message": "Selected photos duplicated successfully."}
    except Exception as e:
        return JSONResponse(content={"error": str(e)}, status_code=500)

@app.get("/photos")
def photos(page: int = 1, sort_by: str = "name", reverse: bool = False):
    photos_dir = "../photos"
    all_photos = [f for f in os.listdir(photos_dir) if os.path.isfile(os.path.join(photos_dir, f))]

    if sort_by == "name":
        all_photos.sort()
    elif sort_by == "date_added":
        all_photos.sort(key=lambda x: os.path.getctime(os.path.join(photos_dir, x)))
    elif sort_by == "date_taken":
        try:
            from PIL import Image
            from PIL.ExifTags import TAGS

            def get_exif_date(photo_path):
                try:
                    image = Image.open(photo_path)
                    exif_data = image._getexif()
                    if exif_data:
                        for tag, value in exif_data.items():
                            if TAGS.get(tag) == "DateTimeOriginal":
                                return value
                except:
                    return None
                return None

            all_photos.sort(key=lambda x: get_exif_date(os.path.join(photos_dir, x)) or "")
        except ImportError:
            return JSONResponse(content={"error": "Pillow library is required for sorting by date taken."}, status_code=500)

    if reverse:
        all_photos.reverse()

    # photos_per_page = 32 #6
    start_index = (page - 1) * photos_per_page
    end_index = start_index + photos_per_page
    paginated_photos = all_photos[start_index:end_index]

    photo_paths = [f"/photos/{photo}" for photo in paginated_photos]

    return {"photos": photo_paths, "page": page, "total_pages": (len(all_photos) + photos_per_page - 1) // photos_per_page}


db_path = "./tags.json"
if not os.path.exists(db_path):
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    db = TinyDB(db_path)
    table = db.table("photos")
else:
    db = TinyDB(db_path)
    table = db.table("photos")

all_tags=set()
tags_file = "./tags.list"
if os.path.exists(tags_file):
    with open(tags_file, "r") as f:
        all_tags = set(f.read().splitlines())

@app.get("/set-tags")
def set_tags(photo_name: str, tags: str):
    try:
        tags_list = tags.split(',')
        # if "" in tags_list:
        #     tags_list.remove("")
        if tags_list==[""]:
            tags_list = []
        for tag in tags_list:
            if tag not in all_tags:
                all_tags.add(tag)
                with open(tags_file, "a") as f:
                    f.write(f"{tag}\n")
        Photo = Query()
        result = db.update({"tags": tags_list}, Photo.name == photo_name)
        if result:
            return {"message": "Tags updated successfully."}
        else:
            return JSONResponse(content={"error": "Photo not found."}, status_code=404)
    except Exception as e:
        return JSONResponse(content={"error": str(e)}, status_code=500)

@app.get("/get-tags")
def get_tags(photo_name: str):
    try:
        Photo = Query()
        result = db.search(Photo.name == photo_name)
        if result:
            output= {tag : False for tag in all_tags}  # Initialize all tags as unused
            for tag in result[0]["tags"]:
                output[tag] = True
            # tags_dict = {tag: True for tag in result[0]["tags"]}
            # # Include unused tags from tags.list
            # # tags_file = "./tags.list"
            # for tag in all_tags:
            #     if tag not in tags_dict:
            #         tags_dict[tag] = False

            # return {"tags": sorted(output)}
            return {"tags": output}
        else:
            return JSONResponse(content={"error": "Photo not found."}, status_code=403)
    except Exception as e:
        return JSONResponse(content={"error": str(e)}, status_code=500)


# Mount the server.html file to serve as the root endpoint
app.mount("/", StaticFiles(html=True, directory="./"))


# tasks to do
# manage display clients
    # user can add filters to set what photos end in the display queue per client
# users selects filers, which are automatically applied to each display queue by its filter



from fastapi import FastAPI, File, UploadFile, Form, Request
from fastapi.responses import JSONResponse, HTMLResponse
import os
from fastapi.staticfiles import StaticFiles
from tinydb import TinyDB, Query
from typing import List, Optional

from datetime import datetime
from PIL import Image, ExifTags
import base64

def get_exif_date(photo_path):
    try:
        image = Image.open(photo_path)
        exif_data = image._getexif()
        if exif_data:
            for tag, value in exif_data.items():
                if ExifTags.TAGS.get(tag) == "DateTimeOriginal":
                    return value
    except:
        return None
    return None


app = FastAPI(title="frames")

photos_per_page = 30  # Number of photos to display per page


@app.post("/upload-photos")
def upload_photos(files: list[UploadFile] = File(...)):
    try:
        for file in files:
            file_path = f"../photos/{file.filename}"
            with open(file_path, "wb") as f:
                f.write(file.file.read())
            # Get properties
            date_added = os.path.getctime(file_path)
            date_taken = get_exif_date(file_path)
            # Add entry to TinyDB with properties
            db.insert({"name": file.filename, "tags": [], "date_added": date_added, "date_taken": date_taken})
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
    Photo = Query()
    # Fetch all photo records from DB
    photo_records = {item["name"]: item for item in db.all()}

    if sort_by == "name":
        all_photos.sort()
    elif sort_by == "date_added":
        all_photos.sort(key=lambda x: photo_records.get(x, {}).get("date_added", 0))
    elif sort_by == "date_taken":
        all_photos.sort(key=lambda x: photo_records.get(x, {}).get("date_taken", "") or "")

    if reverse:
        all_photos.reverse()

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

# --- Display Clients DB ---
clients_db_path = "./clients.json"
if not os.path.exists(clients_db_path):
    os.makedirs(os.path.dirname(clients_db_path), exist_ok=True)
    clients_db = TinyDB(clients_db_path)
else:
    clients_db = TinyDB(clients_db_path)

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

@app.get("/meta")
def meta(photo_name: str):
    try:
        Photo = Query()
        result = db.search(Photo.name == photo_name)
        if result:
            photo_data = result[0]
            return {
                "date_added": photo_data.get("date_added"),
                "date_taken": photo_data.get("date_taken")
            }
        else:
            return JSONResponse(content={"error": "Photo not found."}, status_code=404)
    except Exception as e:
        return JSONResponse(content={"error": str(e)}, status_code=500)


@app.get("/cache-photo-properties")
def cache_photo_properties():
    photos_dir = "../photos"
    updated = 0
    for photo_name in os.listdir(photos_dir):
        photo_path = os.path.join(photos_dir, photo_name)
        if os.path.isfile(photo_path):
            Photo = Query()
            result = db.search(Photo.name == photo_name)
            if result:
                date_added = os.path.getctime(photo_path)
                date_taken = get_exif_date(photo_path)
                db.update({"date_added": date_added, "date_taken": date_taken}, Photo.name == photo_name)
                updated += 1
    return {"message": f"Updated {updated} photo records with cached properties."}

@app.post("/replace-photo")
def replace_photo(photo_name: str = Form(...), edited_photo: str = Form(...)):
    try:
        photo_path = f"../photos/{photo_name}"
        if os.path.exists(photo_path):
            # Decode the base64 image and save it
            with open(photo_path, "wb") as f:
                f.write(base64.b64decode(edited_photo.split(",")[-1]))
            return {"message": "Photo replaced successfully."}
        else:
            return JSONResponse(content={"error": "Photo not found."}, status_code=404)
    except Exception as e:
        return JSONResponse(content={"error": str(e)}, status_code=500)

# Mount the server.html file to serve as the root endpoint
app.mount("/", StaticFiles(html=True, directory="./"))

# --- Display Clients Management Endpoints ---

@app.get("/clients")
def get_clients():
    print("Fetching clients...")
    clients = clients_db.all()
    # Ensure each client has 'name', 'photos', 'tags'
    for c in clients:
        c.setdefault('photos', [])
        c.setdefault('tags', [])
    return {"clients": clients}

@app.post("/clients")
async def add_client(data: dict):
    name = data.get("name", "").strip()
    if not name:
        return JSONResponse(content={"error": "Client name required."}, status_code=400)
    Client = Query()
    if clients_db.search(Client.name == name):
        return JSONResponse(content={"error": "Client already exists."}, status_code=400)
    clients_db.insert({"name": name, "photos": [], "tags": []})
    return {"message": "Client added."}

@app.delete("/clients/{client_name}")
def delete_client(client_name: str):
    Client = Query()
    result = clients_db.remove(Client.name == client_name)
    if result:
        return {"message": "Client deleted."}
    else:
        return JSONResponse(content={"error": "Client not found."}, status_code=404)

@app.post("/clients/{client_name}/photos")
async def add_photo(client_name: str, data: dict):
    photo = data.get("photo", "").strip()
    if not photo:
        return JSONResponse(content={"error": "Photo name required."}, status_code=400)
    Client = Query()
    clients = clients_db.search(Client.name == client_name)
    if not clients:
        return JSONResponse(content={"error": "Client not found."}, status_code=404)
    client = clients[0]
    if photo not in client.get("photos", []):
        client["photos"].append(photo)
        clients_db.update({"photos": client["photos"]}, Client.name == client_name)
    return {"message": "Photo added."}

@app.delete("/clients/{client_name}/photos/{photo}")
def remove_photo(client_name: str, photo: str):
    Client = Query()
    clients = clients_db.search(Client.name == client_name)
    if not clients:
        return JSONResponse(content={"error": "Client not found."}, status_code=404)
    client = clients[0]
    if photo in client.get("photos", []):
        client["photos"].remove(photo)
        clients_db.update({"photos": client["photos"]}, Client.name == client_name)
    return {"message": "Photo removed."}

@app.post("/clients/{client_name}/tags")
async def add_tag(client_name: str, data: dict):
    tag = data.get("tag", "").strip()
    if not tag:
        return JSONResponse(content={"error": "Tag required."}, status_code=400)
    Client = Query()
    clients = clients_db.search(Client.name == client_name)
    if not clients:
        return JSONResponse(content={"error": "Client not found."}, status_code=404)
    client = clients[0]
    if tag not in client.get("tags", []):
        client["tags"].append(tag)
        clients_db.update({"tags": client["tags"]}, Client.name == client_name)
    return {"message": "Tag added."}

@app.delete("/clients/{client_name}/tags/{tag}")
def remove_tag(client_name: str, tag: str):
    Client = Query()
    clients = clients_db.search(Client.name == client_name)
    if not clients:
        return JSONResponse(content={"error": "Client not found."}, status_code=404)
    client = clients[0]
    if tag in client.get("tags", []):
        client["tags"].remove(tag)
        clients_db.update({"tags": client["tags"]}, Client.name == client_name)
    return {"message": "Tag removed."}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("server:app", host="0.0.0.0", port=80, reload=True)
import cloudinary
import cloudinary.uploader
import cloudinary.api
from cloudinary import CloudinaryImage
cloudinary.config(
    cloud_name="dl1gndi8b",
    api_key="818981777183736",
    api_secret="Z1oX9pBqjSLzABNX9gGtSu7g3QI",
    secure=True
)


def get_image(img_url, name):
    try:
        updated = cloudinary.uploader.upload(img_url, public_id=name, unique_filename=False, overwrite=True, invalidate=True, secure=True,
                                             transformation=[{'width': 170, 'height': 170, 'crop': 'fill', 'gravity': 'face'}])
        print(updated)
        return updated['secure_url']
    except:
        """ If user inputs a malicious file or anything"""
        return CloudinaryImage(name).build_url()

"""Pack a built mail into one .eml file with its images embedded.

The HTML names its images by relative path. A mail has no folder, so each image becomes a
part of the message and the HTML points at it by content id (cid:). The file can be opened
in a mail program to look at, or handed to any sender.
"""
import mimetypes
import os
import re
from email.message import EmailMessage
from email.utils import formatdate, make_msgid

IMG_SRC = re.compile(r'(<img\b[^>]*?\ssrc=")([^"]+)(")')


def embed(page, base_dir):
    """Rewrite local <img> sources to cid: references. Returns (html, [(cid, path)])."""
    parts, seen = [], {}

    def swap(m):
        src = m.group(2)
        if re.match(r"(https?:)?//|data:|cid:", src):
            return m.group(0)
        path = os.path.join(base_dir, src)
        if not os.path.isfile(path):
            raise FileNotFoundError("image named in the HTML is missing: %s" % src)
        if src not in seen:
            seen[src] = make_msgid(domain="mailframe.local")[1:-1]
            parts.append((seen[src], path))
        return "%scid:%s%s" % (m.group(1), seen[src], m.group(3))

    return IMG_SRC.sub(swap, page), parts


def message(out_dir, sender, to, subject):
    """An EmailMessage from a built folder: its mail.txt, then its index.html with the images as related parts.

    Both parts were written by the same build, so they carry the same words for the same reader.
    """
    with open(os.path.join(out_dir, "index.html"), encoding="utf-8") as f:
        page, parts = embed(f.read(), out_dir)
    with open(os.path.join(out_dir, "mail.txt"), encoding="utf-8") as f:
        text = f.read()
    msg = EmailMessage()
    msg["From"], msg["To"], msg["Subject"] = sender, to, subject
    msg["Date"], msg["Message-ID"] = formatdate(localtime=True), make_msgid(domain="mailframe.local")
    msg.set_content(text)
    msg.add_alternative(page, subtype="html")
    body = msg.get_payload()[1]
    for cid, path in parts:
        kind = (mimetypes.guess_type(path)[0] or "application/octet-stream").split("/")
        with open(path, "rb") as f:
            body.add_related(f.read(), maintype=kind[0], subtype=kind[1], cid="<%s>" % cid,
                             filename=os.path.basename(path), disposition="inline")
    return msg


def write(out_dir, path, sender, to, subject):
    msg = message(out_dir, sender, to, subject)
    with open(path, "wb") as f:
        f.write(bytes(msg))
    return os.path.getsize(path)

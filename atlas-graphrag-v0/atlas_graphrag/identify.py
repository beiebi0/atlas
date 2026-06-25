"""Stage A: identify a landmark from a user's photo.

Identification cascade (cheapest/most reliable first, stop when confident):
  1. GPS geofence — EXIF coordinates → narrow to nearby entities
  2. CLIP visual match — embed photo, compare against entity descriptions
  3. OCR fallback — read wall labels/placards (for museum photos)

Each step narrows candidates for the next. Combined score determines the match.

Usage:
    from atlas_graphrag.identify import PhotoIdentifier
    identifier = PhotoIdentifier(graph)
    result = identifier.identify("path/to/photo.jpg")
    # result = {entity_id, score, method, candidates}
"""
import json
import math
from pathlib import Path

from PIL import Image
from PIL.ExifTags import TAGS, GPSTAGS

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def _extract_gps(image_path):
    """Extract GPS coordinates and timestamp from EXIF data.

    Returns {lat, lon, timestamp} or None.
    """
    try:
        img = Image.open(image_path)
        exif = img._getexif()
        if not exif:
            return None

        gps_info = None
        timestamp = None
        for tag_id, value in exif.items():
            tag = TAGS.get(tag_id, tag_id)
            if tag == "GPSInfo":
                gps_raw = {}
                for k, v in value.items():
                    gps_raw[GPSTAGS.get(k, k)] = v
                gps_info = gps_raw
            elif tag == "DateTime":
                timestamp = value

        if not gps_info or "GPSLatitude" not in gps_info:
            return None

        def dms_to_decimal(dms, ref):
            d, m, s = dms
            dec = float(d) + float(m) / 60 + float(s) / 3600
            if ref in ("S", "W"):
                dec = -dec
            return dec

        lat = dms_to_decimal(
            gps_info["GPSLatitude"], gps_info.get("GPSLatitudeRef", "N")
        )
        lon = dms_to_decimal(
            gps_info["GPSLongitude"], gps_info.get("GPSLongitudeRef", "E")
        )
        return {"lat": lat, "lon": lon, "timestamp": timestamp}
    except Exception:
        return None


def _haversine_km(lat1, lon1, lat2, lon2):
    """Great-circle distance between two points in km."""
    R = 6371
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(math.radians(lat1))
        * math.cos(math.radians(lat2))
        * math.sin(dlon / 2) ** 2
    )
    return R * 2 * math.asin(math.sqrt(a))


def _parse_coordinates(coord_str):
    """Parse Wikidata coordinate string like 'Point(28.98 41.008)' into (lat, lon)."""
    if not coord_str or "Point" not in coord_str:
        return None
    try:
        inner = coord_str.replace("Point(", "").replace(")", "")
        lon, lat = inner.split()
        return float(lat), float(lon)
    except Exception:
        return None


class PhotoIdentifier:
    def __init__(self, graph):
        self.graph = graph
        self._clip_model = None
        self._clip_preprocess = None
        self._clip_tokenizer = None
        self._entity_coords = self._load_entity_coords()

    def _load_entity_coords(self):
        """Load entity coordinates from verified data."""
        coords = {}
        verified_path = DATA_DIR / "entities_verified.json"
        if not verified_path.exists():
            return coords
        entities = json.loads(verified_path.read_text(encoding="utf-8"))
        for e in entities:
            if "coordinates" in e and e["coordinates"]:
                parsed = _parse_coordinates(e["coordinates"])
                if parsed:
                    coords[e["id"]] = parsed
        return coords

    def _load_clip(self):
        """Lazy-load CLIP model."""
        if self._clip_model is not None:
            return
        import open_clip
        self._clip_model, _, self._clip_preprocess = (
            open_clip.create_model_and_transforms("ViT-B-32", pretrained="openai")
        )
        self._clip_model.eval()
        self._clip_tokenizer = open_clip.get_tokenizer("ViT-B-32")

    def gps_geofence(self, image_path, radius_km=5.0):
        """Step 1: Find entities near the photo's GPS coordinates.

        Returns list of (entity_id, distance_km) sorted by distance.
        """
        gps = _extract_gps(image_path)
        if not gps:
            return [], gps

        nearby = []
        for eid, (elat, elon) in self._entity_coords.items():
            dist = _haversine_km(gps["lat"], gps["lon"], elat, elon)
            if dist <= radius_km:
                nearby.append((eid, dist))
        nearby.sort(key=lambda x: x[1])
        return nearby, gps

    def clip_match(self, image_path, candidate_ids=None, top_k=5):
        """Step 2: CLIP visual match against entity descriptions.

        If candidate_ids is provided (from GPS), only compares against those.
        Otherwise compares against all entities.
        """
        import torch

        self._load_clip()

        # Embed the photo
        photo = self._clip_preprocess(Image.open(image_path)).unsqueeze(0)
        with torch.no_grad():
            photo_features = self._clip_model.encode_image(photo)
            photo_features /= photo_features.norm(dim=-1, keepdim=True)

        # Build text descriptions for candidates
        from . import graph as G

        if candidate_ids:
            eids = [eid for eid in candidate_ids if eid in self.graph]
        else:
            eids = G.entities(self.graph)

        descriptions = []
        valid_eids = []
        for eid in eids:
            d = self.graph.nodes[eid]
            desc = f'{d["label"]}, {d.get("description", "")} in {d.get("location", "")}'
            descriptions.append(desc)
            valid_eids.append(eid)

        if not descriptions:
            return []

        # Embed descriptions
        text_tokens = self._clip_tokenizer(descriptions)
        with torch.no_grad():
            text_features = self._clip_model.encode_text(text_tokens)
            text_features /= text_features.norm(dim=-1, keepdim=True)

        # Rank by similarity
        sims = (photo_features @ text_features.T).squeeze().tolist()
        if isinstance(sims, float):
            sims = [sims]

        ranked = sorted(zip(valid_eids, sims), key=lambda x: -x[1])
        return ranked[:top_k]

    def _clip_result(self, image_path, candidate_ids, method, gps):
        """Run CLIP over candidate_ids (or all entities if None) and build a
        result dict, or None if CLIP returns no match.
        """
        clip_results = self.clip_match(image_path, candidate_ids=candidate_ids)
        if not clip_results:
            return None
        best_eid, best_score = clip_results[0]
        return {
            "entity_id": best_eid,
            "score": best_score,
            "method": method,
            "gps": gps,
            "candidates": [
                {"id": eid, "score": round(s, 3)} for eid, s in clip_results
            ],
        }

    def identify(self, image_path, gps_radius_km=5.0, fallback_radius_km=50.0):
        """Run the full identification cascade.

        Returns {entity_id, score, method, gps, candidates}.
        """
        # Step 1: GPS geofence
        nearby, gps = self.gps_geofence(image_path, radius_km=gps_radius_km)

        if nearby:
            # GPS found nearby entities — use CLIP to pick the best one
            candidate_ids = [eid for eid, _ in nearby]
            result = self._clip_result(image_path, candidate_ids, "gps+clip", gps)
            if result:
                return result

            # GPS match but CLIP unavailable — use closest by distance
            return {
                "entity_id": nearby[0][0],
                "score": max(0, 1.0 - nearby[0][1] / gps_radius_km),
                "method": "gps_only",
                "gps": gps,
                "candidates": [
                    {"id": eid, "distance_km": round(d, 2)} for eid, d in nearby[:5]
                ],
            }

        # Step 2: No nearby entities — retry GPS geofence at a wider radius
        if gps:
            nearby_wide, _ = self.gps_geofence(image_path, radius_km=fallback_radius_km)
            if nearby_wide:
                candidate_ids = [eid for eid, _ in nearby_wide]
                result = self._clip_result(image_path, candidate_ids, "gps_wide+clip", gps)
                if result:
                    return result

        # Step 3: Full CLIP search (no GPS narrowing)
        result = self._clip_result(image_path, None, "clip_only", gps)
        if result:
            return result

        # No match anywhere
        return {
            "entity_id": None,
            "score": 0.0,
            "method": "none",
            "gps": gps,
            "candidates": [],
        }

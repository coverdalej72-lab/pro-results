# Image integration testing rules
- Always use base64-encoded images (JPEG, PNG, WEBP only). No SVG/BMP/HEIC.
- No blank/solid-colour images; must contain real visual features (e.g. a rendered table of catch numbers).
- Re-detect MIME after any conversion. Animated images: first frame only.
- Resize large images to reasonable bounds.
- Endpoint: POST /api/catches/parse-ai {"image_base64": "data:image/png;base64,..."} -> {date, rows:[{grower,shed,age,birds,estimate,actual,total_kg}]}

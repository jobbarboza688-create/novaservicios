"""Gráficos remotos sin credenciales ni nombres del dominio en la petición."""
import base64
import json
import math
from http.client import HTTPException
from urllib.error import URLError
from urllib.request import Request, urlopen

ENDPOINT = 'https://quickchart.io/chart'
MAX_BYTES = 2 * 1024 * 1024


def bar_chart(chart):
    """Recibe report_data['chart']; devuelve PNG base64 o None ante un fallo.

    Las etiquetas originales nunca salen del servidor. El timeout de urllib
    es de 5 s por operación de red; no se realizan reintentos.
    """
    try:
        values = [float(value) for value in chart['values']]
        if not values or len(values) != len(chart['labels']):
            return None
        if any(not math.isfinite(v) or not 0 <= v <= 100 for v in values):
            return None
        payload = {
            'version': '4', 'format': 'png', 'width': 900, 'height': 400,
            'devicePixelRatio': 1, 'backgroundColor': 'white',
            'chart': {'type': 'bar', 'data': {
                'labels': [f'Proyecto {i + 1}' for i in range(len(values))],
                'datasets': [{'label': 'Avance actual (%)', 'data': values,
                              'backgroundColor': '#ac8caf'}]},
                'options': {'scales': {'y': {'beginAtZero': True, 'max': 100}}}},
        }
        request = Request(ENDPOINT, data=json.dumps(payload, allow_nan=False).encode(),
                          headers={'Content-Type': 'application/json', 'Accept': 'image/png'},
                          method='POST')
        with urlopen(request, timeout=5) as response:
            if response.status != 200 or response.headers.get_content_type() != 'image/png':
                return None
            png = response.read(MAX_BYTES + 1)
        # Reject text, truncated images and excessive responses. Never embed SVG/HTML.
        if (len(png) > MAX_BYTES or len(png) < 45
                or not png.startswith(b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR')
                or not png.endswith(b'\x00\x00\x00\x00IEND\xaeB`\x82')):
            return None
        return base64.b64encode(png).decode('ascii')
    except (URLError, OSError, HTTPException, ValueError, TypeError, KeyError):
        return None

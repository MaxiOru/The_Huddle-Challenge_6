import time
import requests


def get_with_retry(url):
    """GET con reintentos simples (logs mínimos)."""
    timeout = 3.0
    retries = 2
    backoff = 0.3
    total_intentos = retries + 1

    ultimo_error = None

    for intento in range(total_intentos):
        nro = intento + 1
        try:
            resp = requests.get(url, timeout=timeout)
            sc = resp.status_code
            if sc == 200:
                # Solo informar si hubo reintentos previos
                if intento > 0:
                    print(f"[retry] éxito en intento {nro}")
                return resp
            else:
                ultimo_error = f"HTTP {sc}"
        except Exception as e:
            ultimo_error = f"excepción: {e}"

        # Programar reintento si quedan intentos
        if intento < retries:
            print(f"[retry] reintentando en {backoff}s ({nro}/{total_intentos}) - {ultimo_error}")
            time.sleep(backoff)

    # Agotados los intentos
    print(f"[retry] agotado tras {total_intentos} intentos - último error: {ultimo_error}")
    return None

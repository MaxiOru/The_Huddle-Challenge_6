import time
import requests


def get_with_retry(url):
    """reintentos simples (logs mínimos)."""
    timeout = 5.0
    retries = 2
    backoff = 0.3
    total_intentos = retries + 1

    error = None

    for intento in range(total_intentos):
        nro = intento + 1
        try:
            resp = requests.get(url, timeout=timeout)
            status_c = resp.status_code
            if status_c == 200:
                # Solo informar si hubo reintentos previos
                if intento > 0:
                    print(f"[retry] éxito en intento {nro}")
                return resp
            else:
                error = f"HTTP {status_c}"
        except Exception as e:
            error = f"excepción: {e}"

        # Programar reintento si quedan intentos
        if intento < retries:
            print(f"[retry] reintentando en {backoff}s")
            time.sleep(backoff)

    # Agotados los intentos
    print(f"[retry] agotado tras {total_intentos} intentos - último error: {error}")
    return None

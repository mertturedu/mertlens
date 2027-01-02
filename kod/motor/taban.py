"""mflux modelleriyle aynı arayüz: generate_image(...) -> .image / .save(path), callbacks.register(izleyici)."""

import kurallar


class Sonuc:
    def __init__(self, resim):
        self.image = resim

    def save(self, path):
        self.image.save(path, exif=kurallar.sentetik_exif())


class Model:
    def __init__(self):
        self.izleyiciler = []
        self.callbacks = self

    def register(self, izleyici):
        self.izleyiciler.append(izleyici)

    def generate_image(
        self, *, seed, prompt, num_inference_steps, width, height,
        guidance=None, image_paths=None, image_path=None, image_strength=None,
    ):  # fmt: skip
        kurallar.prompt_denetle(prompt)
        # mflux'ta image_strength korunan pay, diğer motorlarda strength eklenen gürültü payıdır
        guc = None if image_path is None else 1 - image_strength
        return Sonuc(
            self.ciz(
                seed=seed, prompt=prompt, adim=num_inference_steps, genislik=width, yukseklik=height,
                kilavuz=guidance, referanslar=list(image_paths or []), zemin=image_path, guc=guc,
            )
        )  # fmt: skip

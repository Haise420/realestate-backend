from django.core.management.base import BaseCommand
from api.models import Category


class Command(BaseCommand):
    help = "Seed categories from old map"

    def handle(self, *args, **kwargs):

        data = {
            "stanovi": [
                "garsonjera",
                "jednosoban_stan",
                "dvosoban_stan",
                "trosoban_stan",
                "cetvorosoban_stan",
                "petosoban_stan",
            ],
            "kuce": [
                "porodicna_kuca",
                "kuce_sa_vise_stanova",
                "montazne_kuce",
                "duplex_kuce",
            ],
            "sobe": [],
            "ostali_tipovi_prostora": [
                "garaze_i_parking_mesta",
                "bastenska_kucica_zimovnik",
                "skladista_ostave",
                "prostorije_za_hobi",
            ],
            "gradjevinska_zemljista": [],
            "poljoprivredna_zemljista": [
                "vocnjak",
                "livada_pasnjak",
                "obradiva_zemlja",
                "sumsko_zemljiste",
            ],
            "vikendice_i_brvnare": [
                "pokretna_kuca_bungalov",
                "brvnara",
                "vikendica_kuca_za_odmor",
            ],
            "stan_na_dan": [
                "apartmani_u_hotelu",
                "apartmani_u_kuci",
                "apartmani_u_stambenoj_zgradi",
            ],
            "poslovni_prostori": [
                "kancelarije",
                "poslovna_zgrada",
                "komercijalni_objekat_lokal",
                "magacin",
                "ordinacija",
            ],
            "ugostiteljski_objekti": [
                "restoran",
                "hotel_prenociste",
                "kafici",
            ],
            "sportski_objekti": [
                "spa_centar",
                "sportski_objekat",
            ],
            "proizvodni_objekti": [
                "poljoprivredni_objekti",
                "proizvodni_prostor",
                "radionice_servisi",
            ],
        }

        for parent_name, children in data.items():
            parent_slug = parent_name.lower().replace(" ", "_")

            parent, _ = Category.objects.get_or_create(
                slug=parent_slug,
                defaults={"name": parent_name}
            )

            for child_slug in children:
                Category.objects.get_or_create(
                    slug=child_slug,  # 🔥 KLJUČNO
                    defaults={
                        "name": child_slug.replace("_", " ").capitalize(),
                        "parent": parent,
                    },
                )

        self.stdout.write(self.style.SUCCESS("Categories seeded successfully!"))
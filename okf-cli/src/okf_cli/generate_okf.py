from datetime import datetime, timezone
from pathlib import Path

brain_dir = Path("/home/dberns/Projects/github/DanielBerns/my-brain")
people_dir = brain_dir / "personal" / "people"
projects_dir = brain_dir / "personal" / "projects"


def generate_frontmatter(
    type_name: str, title: str, description: str, tags: list[str]
) -> str:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    tags_str = ", ".join(tags)
    return f"""---
type: {type_name}
title: {title}
description: {description}
tags: [{tags_str}]
timestamp: {now}
---
"""


def main() -> None:
    # 1. Generate People index.md
    if not people_dir.exists():
        print(f"Directory {people_dir} does not exist, skipping.")
        return

    people_dirs = sorted([d for d in people_dir.iterdir() if d.is_dir()])
    people_index_path = people_dir / "index.md"
    with people_index_path.open("w") as f:
        f.write(
            "# People\n\nDirectory of individuals and their associated documents.\n\n"
        )
        for d in people_dirs:
            title = d.name.replace("_", " ").title()
            f.write(f"* [{title}]({d.name}/index.md)\n")

    # 2. Generate each person's index.md
    for d in people_dirs:
        title = d.name.replace("_", " ").title()
        path = d / "index.md"
        frontmatter = generate_frontmatter(
            "Person", title, f"Information and documents for {title}.", ["person"]
        )
        with path.open("w") as f:
            f.write(frontmatter + "\n# Assets\n\n")

            info_path = d / "info.md"
            if info_path.exists():
                f.write("* [info.md](./info.md)\n")

            assets_dir = d / "assets"
            if assets_dir.exists():
                for asset in sorted(assets_dir.iterdir()):
                    f.write(f"* [{asset.name}](assets/{asset.name})\n")

            la_perla_assets_dir = d / "la_perla_assets"
            if la_perla_assets_dir.exists():
                f.write("\n# La Perla Assets\n\n")
                for asset in sorted(la_perla_assets_dir.iterdir()):
                    f.write(f"* [{asset.name}](la_perla_assets/{asset.name})\n")

    # 3. Generate Spanish Citizenship Project index.md
    sc_dir = projects_dir / "spanish_citizenship"
    sc_dir.mkdir(parents=True, exist_ok=True)
    sc_index_path = sc_dir / "index.md"
    sc_frontmatter = generate_frontmatter(
        "Project",
        "Spanish Citizenship (LMD)",
        "General remarks and details for the Spanish citizenship process (Ley de Memoria Democrática).",
        ["project", "immigration", "spain"],
    )
    with sc_index_path.open("w") as f:
        f.write(sc_frontmatter + "\n")
        f.write(
            "This project tracks the application process for Spanish citizenship under the Ley de Memoria Democrática (LMD).\n\n"
        )
        f.write("# General Forms and Shared Documents\n\n")
        f.write(
            "General forms and instructions are stored here. Individual documents (like birth certificates and Anexos) are distributed to each applicant's personal folder.\n\n"
        )
        assets_dir = sc_dir / "assets"
        if assets_dir.exists():
            for asset in sorted(assets_dir.iterdir()):
                f.write(f"* [{asset.name}](assets/{asset.name})\n")

        f.write("\n# Applicants\n\n")
        f.write(
            "* [Gabriel Alejandro Berns](/personal/people/berns_gabriel_alejandro/index.md)\n"
        )
        f.write("* [Maria Lara Berns](/personal/people/berns_maria_lara/index.md)\n")
        f.write(
            "* [Mariana Veronica Whitty](/personal/people/whitty_mariana_veronica/index.md)\n"
        )
        f.write(
            "* [Virginia Cristina Whitty](/personal/people/whitty_virginia_cristina/index.md)\n"
        )
        f.write("* [Gustavo Whitty](/personal/people/whitty_gustavo/index.md)\n")
        f.write(
            "* [Julian Matias Whitty](/personal/people/whitty_julian_matias/index.md)\n"
        )

    # 4. Generate La Perla Project index.md
    lp_dir = projects_dir / "la_perla"
    lp_dir.mkdir(parents=True, exist_ok=True)
    lp_index_path = lp_dir / "index.md"
    lp_frontmatter = generate_frontmatter(
        "Project",
        "La Perla Business",
        "General remarks and details for the La Perla business.",
        ["project", "business", "la_perla"],
    )
    with lp_index_path.open("w") as f:
        f.write(lp_frontmatter + "\n")
        f.write("This project tracks assets and information related to La Perla.\n\n")
        f.write(
            "The raw assets and logo files are stored in [Virginia Cristina Whitty's folder](/personal/people/whitty_virginia_cristina/index.md#la-perla-assets).\n"
        )

    # 5. Generate Miscellaneous Assets Index
    assets_index_path = brain_dir / "personal" / "assets_index.md"
    with assets_index_path.open("w") as f:
        f.write("# Miscellaneous Assets Index\n\n")
        f.write(
            "Index of individual files and assets found in personal folders that might be of interest (e.g., rentals, standalone documents).\n\n"
        )

        for d in people_dirs:
            assets_dir = d / "assets"
            if assets_dir.exists():
                for asset in sorted(assets_dir.iterdir()):
                    # Exclude standard LMD forms/citizenship scans if we want to highlight "miscellaneous"
                    # but for now we list non-PDF/non-image text files or files with specific keywords.
                    if asset.name.endswith(".txt") or "alquiler" in asset.name.lower():
                        title = d.name.replace("_", " ").title()
                        f.write(
                            f"* **{title}**: [{asset.name}](/personal/people/{d.name}/assets/{asset.name})\n"
                        )


if __name__ == "__main__":
    main()

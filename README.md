# Technocore Mark Hybrid

![Technocore mascot cover](docs/technocore-mascot-cover.png)

Many agents. One core. This proposal presents Technocore as a friendly technical mascot: an octagonal protocol core with three visible agent access points and one intentionally solid reserve corner. The flat mark keeps the parent Chip's `8M` octagon and `2M` chamfer logic, while the rendered mascot turns the same idea into a social-ready graphic for YouTube and X.

## Mascot Graphics

| Asset | Purpose |
| --- | --- |
| `docs/technocore-mascot-cover.png` | 16:9 YouTube/X cover graphic with space for title overlay |
| `docs/technocore-mascot-square.png` | Square social preview / avatar-style mascot poster |

![Technocore square mascot](docs/technocore-mascot-square.png)

## Module Construction

| Item | Value |
| --- | --- |
| Module unit | `M = 10` local units |
| Mark body | `8M x 8M` solid octagon |
| Corner cuts | `2M` at the four 45 degree corners |
| Normal apertures | Three `1M x 1M` true cutouts at `(5M,1M)`, `(5M,5M)`, `(2M,5M)` |
| Small master apertures | Three `1.8M x 1.8M` true cutouts for sub-24px use |
| Solid corner | Top-left corner intentionally remains unopened |

## Deliverables

- `dist/mark-cyan.svg`
- `dist/mark-base.svg`
- `dist/mark-ice.svg`
- `dist/mark-small-cyan.svg`
- `dist/lockup-primary.svg`
- `dist/lockup-reverse.svg`
- `dist/lockup-onecolor-dark.svg`
- `dist/lockup-onecolor-light.svg`
- PNG exports in `dist/png/`
- Small-size render checks in `renders/`
- Social copy in `social/`

## Guideline Check

| Guideline | How this entry satisfies it |
| --- | --- |
| Aperture is a true cut | All mark SVGs use one compound path with `fill-rule="evenodd"`; the apertures are transparent holes. |
| Exactly one accent | Accent variants use only FLOP Cyan for the icon; wordmark is Base or Ice White and the tagline is Grey. One-color lockups use a single ink. |
| Flat fills only | No gradients, glows, shadows, strokes, masks, filters, or opacity values are used. |
| Grid-resolved vertices | Every body point is derived from `M`, `8M`, and `2M`; apertures are module-derived. |
| Minimum size and small master | `mark-small-cyan.svg` widens apertures to 1.8M and is rendered at 16, 24, and 32px for inspection. |
| Display type | Wordmark and tagline are Space Mono Bold converted to SVG path outlines. |
| Distinct from diagonal-aperture entry | This mark uses three separate axis-aligned corner apertures, not a single stretched diagonal aperture. |

## Generate

```bash
npm install
python -m pip install -r requirements.txt
python generate_assets.py
```

The generator prints the module measurements it used before writing assets, so the drawing and documentation stay tied to the same constants.

## Font

Space Mono Bold is sourced from the official Google Fonts `googlefonts/spacemono` repository and redistributed under the SIL Open Font License. See `assets/fonts/OFL.txt`.

## License

MIT for this artwork and generator. Space Mono remains under the SIL Open Font License.

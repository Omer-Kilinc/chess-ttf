// Shapes the typed moves with Chess.ttf and returns what to draw.
// The font chooses every move. Nothing in here knows about chess.
import * as hb from './harfbuzz/index.mjs'

// HarfBuzz limits its work by text length. Characters the font lacks, put in
// front of the moves, raise that limit. They come out as glyph 0 and are dropped.
const PADDING = '\u0001'.repeat(16384)

const loading = load()

async function load() {
  const response = await fetch('../Chess.ttf')
  if (!response.ok) throw new Error(response.statusText)
  const face = new hb.Face(new hb.Blob(await response.arrayBuffer()))
  const palette = face.getColorPalettes()[0].colors.map(c => `rgba(${c.red},${c.green},${c.blue},${c.alpha / 255})`)
  return { face, palette, font: new hb.Font(face) }
}

const paths = new Map()
function path(font, glyph) {
  if (!paths.has(glyph)) paths.set(glyph, font.glyphToPath(glyph))
  return paths.get(glyph)
}

onmessage = async ({ data: text }) => {
  try {
    const { face, palette, font } = await loading
    const buffer = new hb.Buffer()
    buffer.addText(PADDING + (text || 'v'))
    buffer.guessSegmentProperties()
    hb.shape(font, buffer)

    const shapes = []
    let x = 0
    for (const g of buffer.getGlyphInfosAndPositions()) {
      if (g.codepoint === 0) continue
      const layers = face.getGlyphColorLayers(g.codepoint)
      for (const { glyph, colorIndex } of layers.length ? layers : [{ glyph: g.codepoint }]) {
        const d = path(font, glyph)
        if (d) shapes.push({ d, x: x + g.xOffset, fill: palette[colorIndex] ?? 'currentColor' })
      }
      x += g.xAdvance
    }
    const { ascender, descender } = font.hExtents()
    postMessage({ shapes, box: [0, -ascender, x, ascender - descender] })
  } catch (error) {
    postMessage({ error: String(error) })
  }
}

postMessage({ ready: true })

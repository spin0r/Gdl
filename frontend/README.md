# Gallery-DL web interface

FastAPI serves the generated index.html and dist/assets files. Edit src/ and run
`npm ci` followed by `npm run build` from this directory to refresh both.
Include the generated index.html and dist/ when deploying. The production server
does not need Node.js.

For development, run `python server.py` from the repository root with the Python
dependencies installed. In this directory run `npm run dev` using Node.js 22.12+
and open the URL printed by Vite. The dev server forwards /api to port 10000.
Run `npm run check` to check Svelte and TypeScript.

The button component is adapted from shadcn-svelte. Its license is in src/lib/LICENSE.

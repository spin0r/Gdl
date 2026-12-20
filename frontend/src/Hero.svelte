<script lang="ts">
  const ridges = ["#ae5637", "#783b2b", "#4a2924", "#2a1d1e", "#151417"].map(
    (fill, layer) => {
      let path = "M0 230";
      for (let x = 0; x <= 640; x += 2) {
        const t = x + layer * 155;
        const y =
          140 +
          layer * 20 -
          Math.abs(x - 390) * 0.22 +
          15 * Math.sin(t / 54) +
          6 * Math.cos(t / 16) +
          3 * Math.sin(t / 5) +
          2 * Math.cos(t * 7);
        path += ` L${x} ${Math.round(y)}`;
      }
      return { fill, d: path + " L640 230Z" };
    },
  );
</script>

<section class="hero">
  <svg id="landscape" viewBox="0 0 640 230" aria-hidden="true">
    <defs>
      <linearGradient id="sun" x2="0" y2="1">
        <stop stop-color="#ffbb66" />
        <stop offset="1" stop-color="#ff4926" />
      </linearGradient>
    </defs>
    <circle cx="400" cy="123" r="83" fill="url(#sun)" />
    <g fill="none" stroke="#ff9554" opacity=".22">
      <circle cx="400" cy="123" r="99" />
      <circle cx="400" cy="123" r="123" />
      <circle cx="400" cy="123" r="155" />
    </g>
    <path
      fill="#241715"
      d="M348 82q9 0 13 4q4-8 15-10q-10 5-14 14z M391 66q6 0 10 3q4-5 10-5l-10 8z M382 98l9 2 7-5-7 8z"
    />
    {#each ridges as ridge}<path {...ridge} />{/each}
  </svg>
  <h2>Media extractor</h2>
  <p>
    Get direct links to images, videos and audio <br />from supported sites.
  </p>
</section>

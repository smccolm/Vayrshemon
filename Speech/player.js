"use strict";

window.vaySpeech = (() => {
  const $ = id => document.getElementById(id);
  const audio = $("player");
  const pieces = {spoken: "expressive", cadence: "expressive", springbok: "cradle"};
  const readings = {
    expressive: ["Hine e Hine", "Daughter, dear daughter.", "Poetic Anthology · 6,771 / Letter · 816",
      "Play the last three calls with the words hidden. When does the mother seem closest to her daughter?",
      "First she waits. The second call comes quickly, with a lift on ai. After a longer pause she gives the last pelena a little more time."],
    cadence: ["Hine e Hine", "Daughter, dear daughter.", "Poetic Anthology · 6,771 / Letter · 816",
      "Compare the last three calls with the expressive reading.",
      "The first reading and the melodic ending share the opening seven lines. The melody on the last three lines was written for this study."],
    cradle: ["Song of the Springbok Mothers", "A mother calls her young to sleep.", "Poetic Anthology · 6,873 / Letter · 827",
      "The same stanza returns. Listen for the place where the mother pauses the second time.",
      "The first hum stands alone. When the words return, she carries the hum into ai and waits after pel’hā."],
    springbok: ["Song of the Springbok Mothers", "A mother calls her young to sleep.", "Poetic Anthology · 6,873 / Letter · 827",
      "Listen for the two open vowels and the breath that settles into a hum. The whole stanza returns, a little quieter.",
      "The ǀXam lullaby in the anthology gives both stanzas. The synthetic hum still carries a slight vowel sound."],
    commands: ["The cord", "Leave the cord. Do not leave the cord.", "Grammar · 237 / Letter · 52",
      "The second command reverses the first. Listen for ma’ immediately before vute.",
      "Can you hear the distinction at a low volume? The passage tests the force of a small grammatical mark."],
    echo: ["Needle, reed, brook", "Three things joined by an echo.", "Grammar · 233 / Letter · 51",
      "Listen for the ending shared by jelin, vülin and nilin. The three beginnings should remain distinct.",
      "The spelling gives us the shared ending. The accent and vowel qualities are still open for listening and revision."]
  };
  let current = "expressive", repeatFrom = 0, generation = 0;
  function update() {
    const t = audio.currentTime;
    const cues = recordings[current];
    for (const [i, line] of Array.from($("lines").children).entries()) {
      const on = t >= cues[i].start && t < cues[i].end;
      if (line.getAttribute("aria-current") !== String(on))
        line.setAttribute("aria-current", String(on));
    }
  }
  function show() {
    const script = $("script").checked && !$("fontChoice").hidden;
    const list = $("lines");
    list.classList.toggle("script", script);
    list.hidden = $("hide").checked;
    list.replaceChildren();
    recordings[current].forEach((cue, index) => {
      const button = document.createElement("button");
      button.className = "line";
      const num = document.createElement("small");
      num.textContent = String(index+1).padStart(2, "0");
      const text = document.createElement("span");
      text.textContent = script ? cue.native : cue.roman;
      button.setAttribute("aria-label", "Play from " + cue.roman);
      button.append(num, text);
      button.onclick = () => play(index);
      list.append(button);
    });
    update();
  }
  function select(id) {
    if (!Object.hasOwn(recordings, id)) throw new RangeError("Unknown reading");
    const piece = pieces[id] ?? id;
    const notes = readings[id === "spoken" ? "cadence" : id];
    generation++;
    audio.pause();
    current = id;
    repeatFrom = 0;
    $("piece").value = piece;
    $("status").textContent = "";
    ["title", "sub", "source", "note", "context"].forEach((key, i) => {
      $(key).textContent = notes[i];
    });
    $("modes").hidden = piece !== "expressive" && piece !== "cradle";
    $("refrain").hidden = piece !== "expressive";
    for (const btn of $("modes").children) {
      btn.hidden = (pieces[btn.dataset.mode] ?? btn.dataset.mode) !== piece;
      btn.setAttribute("aria-pressed", String(btn.dataset.mode === id));
    }
    const base = "Listening/" + current;
    $("wav").href = audio.src = base + ".wav";
    $("trace").href = base + ".json";
    show();
  }
  async function play(index = 0) {
    const cue = recordings[current][index];
    if (!Number.isInteger(index) || !cue) throw new RangeError("Unknown cue");
    const version = ++generation;
    repeatFrom = index;
    $("status").textContent = "";
    audio.currentTime = index === 0 ? 0 : Math.max(0, cue.start - .09);
    try { await audio.play(); }
    catch (error) {
      if (version === generation && error.name !== "AbortError")
        $("status").textContent = "Press Play or open the WAV below.";
    }
  }
  function display({hidden, script, repeat}) {
    if (hidden !== undefined) $("hide").checked = hidden;
    if (script !== undefined) $("script").checked = script;
    if (repeat !== undefined) $("repeat").checked = repeat;
    show();
  }
  $("piece").onchange = event => select(event.target.value);
  for (const btn of $("modes").children) btn.onclick = () => select(btn.dataset.mode);
  $("back").onclick = () => play();
  $("refrain").onclick = () => play(3);
  $("script").onchange = $("hide").onchange = show;
  audio.ontimeupdate = update;
  audio.onended = () => { if ($("repeat").checked) play(repeatFrom); };
  audio.onerror = () => { $("status").textContent = "Open this page alongside its Listening folder."; };
  select(current);
  document.fonts.load("40px Thimfora").then(fonts => {
    if (fonts.length) { $("fontChoice").hidden = false; show(); }
  }).catch(() => { $("fontChoice").hidden = true; });
  return Object.freeze({
    list: () => Object.keys(recordings), select, play, display,
    pause: () => audio.pause(), resume: () => audio.play(),
    seek: seconds => {
      if (!Number.isFinite(seconds) || seconds < 0 || seconds > audio.duration)
        throw new RangeError("Time outside reading");
      audio.currentTime = seconds;
    },
    status: () => ({study: current, time: audio.currentTime, duration: audio.duration,
      paused: audio.paused, repeatFrom, repeat: $("repeat").checked,
      hidden: $("hide").checked, script: $("script").checked && !$("fontChoice").hidden}),
    cues: () => structuredClone(recordings[current])
  });
})();

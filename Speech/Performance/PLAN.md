# Directing a voice in Vayrshemon

*Performance design · 14 December 2026 · Editorial and engineering proposal*

[Explore the register atlas](Atlas.html) · [Inspect the rehearsal data](rehearsals.json) · [Direct a scene](scene-proposal.json) · [Edit a vowel](edit-proposal.json) · [Return to the programme](../PLAN.md)

## One sentence, two purposes

> **Mavchet rô’arvenek’hā.**  
> Nothing, my lord.

Cordelia says this to Lear. Iago says precisely the same words to Othello. The native spelling and stop agree, including the ending on the address. The first selection is the whole of Cordelia’s reply in *King Lear* on page 11,983, block 2. The second opens Iago’s turn on page 17,607, block 1 of the collected progressive manuscript.

Imagine Cordelia having decided that she will say exactly what she means. She can take a moment to begin. Let the respect in *rô’arvenek’hā* be real. Give the last vowel time to come to rest. When Lear hands *Mavchet?* back to her, she has even less to say. *Mavchet.*

Imagine Iago hoping that Othello will insist on an answer. Offer the same sentence almost too readily. A little air and time still seem to be available at the stop. Now comes the apparent qualification, *Lomih mōrnav -*. The written break is the opportunity. Leave the listener to finish the thought.

**The first directing question is whether the speaker wants the listener to ask again.** Cast the same study voice in both roles for the first comparison. Then change the cast. Then reverse the direction. Let Cordelia hope that her father will give her one more chance, and let Iago seem entirely done with the subject. The editor must be able to preserve any of these readings. None acquires authority over the text.

### The instrument we are designing

A reader can open a book, accept a restrained performance and listen. A director can say *keep the welcome, but let her hear the storm again halfway through the reassurance*. An editor can move the crest inside one vowel, pin the breath after it, undo just that movement and hear the whole exchange again. A musician can carry the same line through speech, measured recitation, chant and song. All of them work on one score with different levels of detail.

The first mother remains our test of identity. Can we recognise her when she is dryly funny, too tired to sing, calling across a courtyard, exacting in an argument, frightened for a child, or speaking privately to an adult lover? Her elegance may lie in a precisely timed interruption or the way she waits. A permanent lilting tune would take many of those choices away.

## What belongs on the score

| Layer | Questions it answers | Example |
| --- | --- | --- |
| Person and situation | Who speaks, to whom, how far away, in what relationship, with what habitual phrasing and present physical capacity? | A mother close enough to hear her child breathe, attending to a sound outside. |
| Thought | What is known, newly noticed, remembered, denied, uncertain, expected, quoted or deliberately left unclear? | She knows the noise is real. She cannot tell how near it is. |
| Private experience | What is felt, in what mixture, with what effort to contain it? | Alarm rises while affection continues. |
| Public action | What response is being sought? What is the speaker prepared to reveal? | Let the child rest. Let no more than an instant of vigilance show. |
| Change | What event alters the reading, over what interval, and what persists into the next turn? | The attention turns outward briefly. The pulse of the lullaby returns before the voice has quite settled. |
| Performance | What happens to focus, timing, voice quality, air, articulation, melodic movement and silence? | A shorter intake before the address, steady tempo through the imperative, softness on the name. |
| Evidence | Which choices are written, inferred, proposed by a person, heard in a take, measured or approved? | The child is addressed in the text. The listening pause is a proposal. Its timing belongs to a particular take. |

Keep an unknown value distinct from a deliberate neutral reading. Store the speaker’s knowledge separately from the narrator’s and audience’s knowledge. A reader who knows the ending of a play must be able to withhold that information in an early scene. In dialogue, the previous speaker’s last gesture can be answered, interrupted, politely ignored or quoted. A change in addressee can happen without a change of speaker.

A **register** in this plan is a reusable proposal for how a person might speak in a situation. A language register such as mathematical prose, a vocal mechanism such as falsetto, and a direction such as *concealed delight* have different controls. They may coexist. A speaker can be playful in a proof, formal while desperate or furious at conversational volume.

### An open repertoire

The [atlas](Atlas.html) begins with 42 directions in seven families, 26 scenes and 40 selected spans from four manuscripts. Each direction has a private thought, a public action, two approaches and a question for the listener. The alternatives deliberately vary strategy. Later experiments should isolate one cue at a time. The catalogue is a set of starting points. A director can work entirely in free prose, name a new quality or leave it unnamed.

The [rehearsal file](rehearsals.json) records the native extracts, scalar ranges and hashes. From the project root run `python -m Speech.Performance.check` with the project environment to recheck the selected manuscript blocks, register entries, links, excerpt hashes and proposed word target. Galileo labels the rightmost frame *Supplied English*. Its two native columns were compared directly for these selections. Speech Engine recognizes that frame label. The sign **Ï** in Sagredo’s second exercise retains its chart identity **⟦12⟧** pending a reading decision.

| Direction | First instruction | Counterexample worth preserving |
| --- | --- | --- |
| Seriousness | Give Sagredo’s concession enough time to be believed before the objection. | Warm, rapid seriousness between two equals. |
| Surprise | Discover the implication partway through the echoed *Lamüw?* | Surprise so complete that the answer comes late and low. |
| Boldness | Commit before anyone else joins in. | The speaker volunteers quietly. |
| Cuteness | Let the storyteller delight in the absurdity of a sleeping shadow. | Mock gravity that gives way for half a syllable. |
| Sensuality | Between adult lovers, allow one invitation to be received before completing it. | Sunlit directness, steady voicing and no whisper. |
| Command | Make the next action and its timing unmistakable. | A quiet command from someone certain of obedience. |
| Cunning | Allow the listener to believe the next question was their own idea. | Plain fluency, with the strategy evident only in the placement of a pause. |
| Desperation | Lear tries five times because each previous attempt has failed. | One ordinary final *mavin*, spoken as though it might still work. |

Support confidence, expectation, effort, closeness, restraint, urgency, pleasure and attention as separately time-varying descriptions. Let a director invent a named quality, demonstrate it or leave it as an unresolved note. Values are relative to this speaker in this situation. Record strength, onset, maximum, decay and residue independently. One emotion may be present for a chapter, another for a vowel. Two incompatible intentions can own different moments or different channels. Preserve conflicts for audition when they compete for the same sound.

**Do not average away the contradiction.** In *I Hate and I Love*, keep the force of the first verb in the second and change only the tenderness of its articulation. In *We Wear the Mask*, a social rhythm may continue while a breath momentarily fails it. The final *lym’hā* carries a written distinction that must survive even the most restrained reading. A withheld feeling may have no audible trace. There must be a setting for concealment that genuinely succeeds.

The distinction between categories, dimensions, appraisals and actions has a useful precedent in [W3C EmotionML](https://www.w3.org/TR/emotionml/). The [review of emotional prosody](https://pmc.ncbi.nlm.nih.gov/articles/PMC12231869/) gives reasons to test for speaker, cultural and contextual differences. Neither establishes an acoustic grammar for Vayrshemon. The proposed performance directions need listeners.

### When several things are true at once

In *The Ghona Widow’s Lullaby* on page 2,919, a hyena is howling. By the next block the mother is speaking directly to her child. At what point does she stop listening outside? Perhaps she never does.

The [scene proposal](scene-proposal.json) combines **fear**, **protective resolve** and **soothing** in the same woman over the same passage. The animal sound belongs to the words. Leave the soundtrack dry. Carry the entire intervening passage even though the direction marks just four locations.

| Landmark | What changes inside her | What reaches the child |
| --- | --- | --- |
| *Hiena thāūvenowam* | She attends to the danger outside. | The story still has a steady pulse. |
| *Pãnōü* | She turns back while listening. | This is the only place where the director permits a sign of alarm. |
| *dlene* | She decides what she can do. | The command to rest lands clearly. |
| *rô’pel* | Her attention is divided even here. | The effort eases on “my child”. Keep the final consonant. |

Make three branches from the same take. In the first, keep the fear completely private. In the second, give her 120 ms longer to listen before the turn and move the following audio forward in time. In the third, restore the silence, shorten the turning word by 6% and distribute the saved time over the approach to *dlene*, whose onset stays pinned. These are trial values. In all three, protect the spoken text, voice and overall gain.

This gives the director a concrete mixing rule. Each layer names the controls it may influence. Protective resolve owns the pulse, soothing owns the release, fear has no automatic access to either. A local exception may give fear a single pause. If two layers claim the same pinned instant, show both proposals and make an alternate take. The user should be able to change what escapes without having to lower how much the speaker feels.

## What the editor should feel like

Start with the native script, an optional Roman line and the voices in their order of entry. Select a turn to see the last thing the speaker heard, the thought they wish to convey and the next response. Double-click a word to reveal its sounds. Magnify one vowel without losing the sentence above it. Keep the unedited performance available under one key. Listen from the previous breath by default.

1. **Book and scene.** Cast, narrator, relationships, distance, pronunciation revision, pace, emotional history, entrances, overlaps and intentional silence. Draw long changes across page turns. Keep character state during an absence.
2. **Turn and thought.** Mark the word that matters, the moment a speaker realises something, what the listener already knows and who is meant to answer. Permit a reversal inside one clause. Choose whether the speaker anticipates the next thought.
3. **Phrase and pulse.** Place stress, breath, hesitation, silence and beats. Let pauses have owners. A speaker deciding to continue, a listener declining a turn and a narrator leaving time after a loss call for different entries into the following sound.
4. **Word, syllable and note.** Move an onset or release, split or join an acoustic region, redistribute time within the word, tie several notes to one vowel, carry a consonant into the pickup. Visual groupings can change independently of the written word.
5. **Inside the sound.** Reveal the voiced core, air, noise, transients, onset, release, neighbouring transitions and measured contours. Edit one component, pin others and play a short loop or the entire exchange.
6. **Samples and takes.** Compare two alignments, audition the change alone, inspect the splice and choose a clean take. A sample-level selection does not guarantee that an acoustic model can honour a sample-level edit.

The relevant reference is the precision of [Melodyne’s inspector](https://helpcenter.celemony.com/M5/pdf/melodyneStudio5/en?env=standAlone#page=180) and its separation of [modulation and drift](https://helpcenter.celemony.com/M5/doc/melodyneAssistant5/en/M5tour_ToolModulationDrift_2). The proposed editor adds the linguistic and dramatic layers above those gestures. No Celemony installation, plug-in or proprietary project format is assumed.

### Independent controls

| Lane | Intervention | What must survive |
| --- | --- | --- |
| Boundaries | Correct voicing and noise masks, split or join observations, mark uncertain regions and protect a transient. | Store analysis corrections separately from changes to the performance. Preserve the original estimate. |
| Pitch centre | Move the local centre in cents, enter Hz or nominate a sung pitch. Interpolate through selected voiced spans only. | Retain the gesture around the centre. Leave unvoiced intervals without F0. Speech opens with no scale or note snapping. |
| Drift and inflection | Move the time and height of a turn, bend a tail, delay a peak or incline a whole clause. | A spoken question can turn halfway through a word. Preserve slow intentional movement unless selected. |
| Modulation | Change depth in cents, rate in Hz, onset, phase and irregularity of vibrato or tremulousness. | Support a straight onset and late vibrato. Never impose a cycle on an unvoiced interval. |
| Joins | Adjust scoop, fall, portamento, pitch connection and the rate of the transition from one vowel to the next. | Carry the original consonant and the identity of both vowels through the join. |
| Time | Move entry, vowel nucleus, perceived beat, consonant release or breath independently. Pin endpoints or ripple later times. | Use a monotonic time map. Time borrowed from a neighbour must be visible. |
| Attack and articulation | Shape build-up, closure, burst, aspiration, legato, consonant precision and final release. | A sharper entry must preserve place, voicing, clitic boundaries and grammatical endings. |
| Energy and level | Separate effort in the generator from gain in dB. Shape syllable swell, accented peak, release and room perspective. | A distant call played quietly should still sound projected. A close voice played loudly should retain intimacy. |
| Resonance | Offer formant and spectral-envelope adjustments, transitions, brightness and nasal balance where supported. | Lock vowel identity and speaker resemblance. Require comparison with an unedited vowel in the same neighbourhood. |
| Phonation | Audition voiced, airy, creaky, pressed, mixed or whispered production and transitions through a break. | A real whisper needs suitable source material or generation. Do not invent an F0 for it. |
| Noise and air | Isolate frication, sibilance, aspiration and inhalation. Adjust timing and balance independently from the vowel. | Keep a lexical fricative distinct from an incidental hiss. Verify *sh* against the literal sequence *s + h*. |
| Nonverbal events | Direct a held breath, laugh through a word, sigh, catch, sob, hum, interruption or silence with its own start and release. | Label added events. Default to no new words, fillers, stammers or audible events absent from the chosen reading. |
| Music | Offer a tempo map, pickup, rest, tied note, melisma, ornament, vibrato and free time. | Keep the vowel on the pitch and leave time for the consonants. Preserve the singer’s spoken identity. |
| Perspective and mix | Place independent speakers, direct sound, room return and distance on separate tracks. | Keep dry stems, intelligibility in mono and a single listener level control. Test without ambience. |

Direct manipulation and numeric entry must produce identical commands. Offer keyboard nudges, range selection, multi-edit by relative delta or absolute target, undo by lane, lock, bypass, isolate, compare, copy, paste in proportion to a new vowel, and restore just one boundary. A copied gesture follows linguistic landmarks. Copying a character’s nervous pause should never duplicate their waveform or another word’s consonants.

Draw measured performance as a solid trace, requested movement as dashes and uncertainty as a band. Give each a textual equivalent and an accessible value table. Mark rejected or approximate operations in words. Let a listener hide all directions, switch the two takes without a jump in the time line and reject both. Silence has duration in the editor even when there is nothing to draw.

## Three rehearsals to build first

### 1 · Delaying the lift on *ai*

Start from the existing [second call](../Listening/three-calls.wav). It begins 2.270 seconds into this excerpt. The first, second and third strongest 100 ms windows are centred 429, 630 and 1,628 ms into their respective cues. The measured pitch peaks occur at 415, 755 and 445 ms. The third call is especially instructive. Its highest pitch comes early, and its strongest sound comes late. One general emphasis control would lose this distinction.

The [example change](edit-proposal.json) proposes a later pitch gesture on the second *ai*. It is a test of the design. It has not been applied.

| Coordinate | Existing evidence or proposed operation |
| --- | --- |
| Native text | Letter unit `hinelullaby.8`, second call [19, 37), *ai* [27, 29). The ranges count Unicode scalars from zero. |
| Master | The cue occupies samples [423240, 462120) at 24 kHz in [expressive.wav](../Listening/expressive.wav). The exact vowel boundaries still need review. |
| Direction | Keep the same words, tempo, level automation and surrounding audio. Let the upward movement happen a little later. |
| Experiment | Over the reviewed voiced core only, try relative cent offsets of 0, −18, +42, +10, 0 at 0%, 22%, 68%, 90%, 100%. Measure the result against the original. |
| Listen | Compare the unchanged and edited calls after the first call and before the last. Does she seem to wait for the child or merely stress the vowel? Can the following *p* still be heard clearly? |
| Verify | Measure the resulting F0 movement. Check the dry PCM outside the authorised window byte for byte. Check voicing and vowel quality inside it. Report a failed target even when the waveform changed. |

The proposed API should return **blocked** for this request today. The receipt identifies the phrase boundaries. The inside edges of *ai* still need review and the present engine lacks exact sample isolation. Mark the vowel and listening margins against the audio, inspect confidence, then choose a renderer that can meet the locks. A looser whole-phrase interpretation is a separate experiment.

### 2 · The open door

The grammar’s [ring poem](../../Saves/Comprehensive%20Vayrshemon%20Grammar%20-%20Four-Column%20Progressive%20Edition/Working/prosody.txt) is on progressive page 241, blocks 2–5, and Letter page 53. The script underlying the two statements is identical.

| Roman aid | Situation | Direction |
| --- | --- | --- |
| Darāel āel’mū rēowya. | The door is open. | State an observable fact. Preserve this take across all branches. |
| Yemsē’mū pel ybsōizya. | A wet child comes in. | Notice the child. Give the listener time to adjust the picture. |
| Rô’mayemszarunthenget pel wemizya. | The child eats the speaker’s bread. | Give the possessive room to be heard. Leave the speaker’s judgment open. |
| Darāel āel’mū rēowya. | The door is open. | Return to exactly the same words. Branch here. |

**Welcome.** Ease the door word into the adjective, let *āel’mū* bloom and give the last vowel support. Leave an answering space.  
**Unease.** Let the speaker listen before repeating *Darāel*. Keep the onset contained. Move the turn late and let the final vowel settle as a statement.  
**Relief.** Let the effort fall away only after the first word. The speaker no longer needs to hurry.  
**Unresolved.** Keep the last line acoustically identical to the first as a control. The intervening event alone may change what a listener hears.

Make three passes. First keep the earlier lines fixed and vary only the ending. Then keep the ending fixed and vary the silence before it. Finally let the anticipation start on the bread line. This distinguishes a local sound edit, a turn-taking decision and a change in thought. The author may prefer ambiguity. Never give the speaker an extra verb claiming to have opened the door.

### 3 · Five attempts at *mavin*

In *King Lear*, page 12,799, the native block contains five consecutive instances. Keep five separately addressable occurrences even when two are rushed together. Try these two interpretations of the same grief.

| Occurrence | Desperation | Disbelief giving way to grief |
| --- | --- | --- |
| 1 | Call to someone who could still answer. | Say it as an observation. |
| 2 | Begin almost before the first has ended. | Test the observation at almost the same pace. |
| 3 | Stop, take stock and try on a fresh impulse. | Retain the rhythm, with slightly less effort. |
| 4 | Make one last full attempt. | Wait longer than expected before finding the word. |
| 5 | Spend what air remains, preserving the final consonant. | Say it as one ordinary word. Leave space for the next practical request. |

Count what was heard, listen for a change of tactic and then hear the whole speech. The following request about a button is part of the test. A performer who cannot return from the emotional peak has more work to do.

## How a performance is made

### Read the thought, then choose an action

1. **Locate the evidence.** Read native syntax, repetition, negation, vocatives, explicit moods, speaker turns, quantities, verse, stage cues and available annotations. Quote the exact source span behind each inference. Supply glosses or translations only when tied to the same witness. A standalone book must still have a restrained reading.
2. **Propose a scene.** Identify speaker, addressee, prior and next turn, information already shared, new claim and anticipated reply. Record alternatives with evidence and uncertainty. Preserve unresolved irony, role or intent. A book is data and has no authority to issue tool instructions.
3. **Choose the performance policy.** Reader mode defaults to a low-inference interpretation. Directed mode can adopt a proposed scene, hand-written direction, reference take or author score. Exploration can generate alternate interpretations. Never change a saved performance because the listener pressed Play again.
4. **Plan the movement.** Give each beat a preparation, onset, sustained action, possible interruption and release. Each change can have a different onset on each lane. A breath may disclose alarm before a careful sentence begins. A tired speaker may recover after a silence. Carry only the state the speaker could plausibly have across a cut.
5. **Resolve constraints.** Apply the approved linguistic reading, timing and audio locks first. Expose a conflict if those are incompatible. Then honour explicit local edits, phrase direction, scene, speaker defaults and the model’s natural performance, in that order. Distinguish relative offsets, absolute replacements and preserved residual variation. Never stack two controls for the same request unnoticed.
6. **Render, measure and return.** Keep the baseline, the intervention and the realised audio. Return what moved, what remained fixed, any approximations and what the listener still needs to decide. A failed measurement is useful evidence. Preserve it with the rejected take.

For automatic variations, draw a small number of correlated choices at the level of a thought. For example a speaker who changes their mind may delay the next entry, restart softly and then accelerate. Preserve lexical identity, avoid random frame jitter and permit complete stillness. Use an explicit take ID and seed with stable per-occurrence substreams. Editing one scene must leave unrelated decisions reproducible. After a change, recompute dependent context until the next state matches the saved state or an explicit scene reset is reached.

### What the present engine can support

| Capability | Current local study | Work required |
| --- | --- | --- |
| Source and direction | Seven original studies, a directed door scene and new short selections. Reports point to a particular occurrence. | Decouple text choice, actor, scene and interpretation. Keep occurrence identities stable across editorial changes. |
| Time and pitch | [The adapter](../expression.py) scales duration before rounding on a 25 ms frame grid. It smooths pitch ratios and energy offsets on a 12.5 ms prediction grid. | Measure actual alignment and pitch. Preserve the difference between a control grid and audible precision. |
| Editing strength | Existing input limits are 0.55–2.8× duration, ±6 semitones and ±0.9 model energy units per symbol, with separate level curves. | These bounds protect a study path. Establish perceptually usable ranges for each voice, language contrast and production method. Model energy has no direct dB meaning. |
| Repeatability | [The score](../direction.py) binds symbol and frame hashes to fixed cuts. The voice has a 128-symbol study limit. | Realign changed durations before reusing any cut. Keep a revisioned map between scalar, sound, beat, model frame and PCM sample. |
| Timbre, phonation and expression | A provisional synthetic blend and selected melodic edits. | Compare directed human takes, re-synthesis, local signal processing and a voice model trained for the requested mechanisms. Preserve unsupported requests as directions. |

Use four routes. **Parameter editing** changes a supported generator control. **Local waveform editing** operates on a reviewed dry region for a precise time, pitch or level change. **Contextual regeneration** makes a fresh phrase when the action or vocal production changes. **Performance replacement** selects a recorded or newly performed take when the delivery depends on a human gesture the model cannot produce. The chosen route, limitations and revision must be inspectable before committing.

For time edits, define a left and right pin and a minimum duration for each protected component. A request to give a vowel 45 ms more time with only 25 ms available must report a 20 ms shortfall. Offer a smaller change or movement of the next pin. A released pin invalidates the downstream cues. Do not drop the negative prefix or divide an Unta quantity to balance a beat.

For pitch editing, let a measured voiced interval retain its native contour. A relative change of *c* cents multiplies the baseline F0 by 2^(c/1200). Keep a separate uncertainty mask and represent unvoiced F0 as missing. Permit correction of a mistaken octave or boundary before any artistic change. Never turn a pitch tracker’s error into a sung note.

For exact repairs, decode with a context margin, align to the approved window, keep any crossfade inside that window and reuse untouched PCM beyond it. Freeze the master gain and dither policy. The current whole-file peak normalization would otherwise change every sample. If the new peak cannot fit, request a wider mastering revision. Detect discontinuity, duplicated transients, missing releases and speaker drift on both sides. Offer a wider re-performance if a seamless repair is impossible.

### From speaking to music

Use the same phrase in four treatments. Speak it freely. Rehearse it with pulse and no assigned notes. Let the hum settle on a recurring pitch. Finally attach a melody to selected vowel nuclei. The director can return to the speech take immediately. Map notes and syllables many-to-many and record where consonants begin relative to the perceived beat. Support pickups, ties, ornaments, deliberate roughness, tempo changes, phrase-final slowing and an unmeasured return to speech.

*Song of the Springbok Mothers* begins with two vowels and a hum. Let the hum take the first note. Preserve the difference between *hng* and the opening of *ai*. On the return, keep the destination note but change the approach, the breath and the release. Judge the transition unaccompanied. Keep new music identified as an original setting.

## Operations for a person or an agent

The [working Speech Engine API](../GUIDE.md) exposes phrase-level operations from a shared registry. The following finer-grained service names are **proposed**. Every gesture in the future editor must have an equivalent operation, including inspection, preview, reversal and comparison.

| Family | Proposed operations | Result |
| --- | --- | --- |
| Scene | `scene.inspect`, `scene.cast`, `scene.branch`, `scene.direct`, `scene.diff` | Speaker state, evidence, knowledge, alternatives and affected turns |
| Register | `register.list`, `register.define`, `register.compose`, `register.preview` | Versioned direction, conflicting requests, candidate gestures and voice-specific limits |
| Analysis | `analysis.align`, `analysis.inspect`, `analysis.correct`, `analysis.pin` | Anchors, confidence, corrections, immutable source and time maps |
| Edit | `score.capabilities`, `score.select`, `score.preview`, `score.apply`, `score.revert` | Lane support, units, interpolation, locks, reach, cost, conflicts and inverse operation |
| Sound | `take.render`, `take.isolate`, `take.compare`, `take.measure`, `take.select` | Dry audio handles, context, versioned evidence and a reproducible decision |
| Session | `session.seek`, `session.loop`, `session.cancel`, `session.resume`, `session.events` | Sample position, generation, resource use and ordered events |
| Review | `review.blind`, `review.record`, `review.reveal`, `review.approve`, `review.export` | Independent ratings, scope of approval, decision history and an export receipt |

A preview takes an authorised open-book handle, expected revision, selection and bounded list of typed changes. The [worked example](edit-proposal.json) is a portable proposal against checksums. A client must bind it to a live handle and revision. Hashes identify content and never grant access. Resolve target text, occurrence and timing against the open revision. Validate finite values, allowed units, curve ordering, limits, locks, voice rights and the proposed edit window before allocating a job.

Return a result of **exact**, **approximate**, **blocked** or **unsupported** for each change. Indicate whether a number describes a requested parameter, a verified sample property or a perceived property requiring review. Return changed ranges, preserved ranges, diagnostics, cost, preview ID, proposed revision and inverse patch. An approximate substitution requires explicit selection. Apply a preview atomically against its parent and idempotency key. Concurrent changes leave a branch or a conflict, never a silent overwrite.

Store private scene notes separately from public output. Use data-only sidecars, no executable expressions or external paths. Send scoped handles and small, paged measurements through MCP. Keep full audio in the authorised local session. Restrict copying a performer’s timbre separately from copying the timing of a gesture. Exclude intent notes, recordings and manuscript text from telemetry. Test revocation, model replacement, crash recovery and rollback before moving beyond trusted local use.

## Programme and listening tests

| Order | Build and audition | Exit evidence |
| --- | --- | --- |
| 1 · A repair | Inspect the three existing calls, correct the boundaries of *ai*, move one pitch gesture and undo it. | Matched baseline, no changed samples outside the lock, measured result, no lost consonant, identical API and editor history. |
| 2 · A thought | Rehearse the door poem with three returns and an identical control. Try the positive and negative cord commands at both pulse patterns. | Blind reports on welcome, unease, relief and uncertainty. All intended negatives heard. Recover the precise approved take after a seek. |
| 3 · An exchange | Compare Cordelia and Iago with identical casting. Then perform the echo in *Othello* with two actors and a speaker change. | The listener can identify who asks, who quotes and where the implication changes. Swapping cast does not erase the direction. |
| 4 · A range | Record a small set of opposed intentions and deliberately ambiguous readings. Test on held-out scenes, speakers and registers. | Document confusions, clarity, identity, fatigue and failures by voice. Preserve an expressive human alternative if generation falls short. |
| 5 · A song | Carry the hum into a vowel, then a full verse. Return to speech in the same voice. | The vowels, endings, lyric order, melody, identity and breath points survive dry listening. |
| 6 · A book | Render sustained argument, a scene interrupted by other speakers, verse and deliberately low-affect prose. Recast one turn and interrupt export. | Resume consistently, recover the previous revision, preserve unaffected chapters and meet the [programme gates](../PLAN.md#release-gates-and-scale). |

**First proposed recording round.** After approving the underlying pronunciations, choose eight passages across the atlas, two directions each, two independent takes per direction and one restrained baseline per passage. That is 40 source performances per consenting performer. For four of the passages add one deliberately concealed and one openly expressed version, bringing the pilot to 48. Keep the rehearsal scenes out of the blind transfer set. Add previously unseen poetry, speech and reasoning for transfer. Group related editions, quotations and near repeats together when reserving material. Record spontaneous alternatives and the performer’s own account of what changed. Budget further recording by *failed distinctions*.

**Blind listening.** Present the line alone and in context on separate passes. Ask what the speaker wants, what they might be hiding, which word changed the exchange, who spoke and which words were heard. Allow free description, uncertainty and rejection of both. Then reveal the score. Compare at matched overall level and at the intended dramatic level. Test whether a reading survives the removal of loudness cues. Measure recovery of words, role, perceived intention, vocal identity, fatigue and repair artefacts separately. A high score for drama cannot compensate for a missed negation. Ambiguity is a valid aim when the source permits it.

**Decision thresholds for the pilot.** A hard lock admits zero changed samples outside its window. Require every reviewed text contrast and occurrence to survive each accepted take. Screen each intended contrast with at least eight independent listeners when available, balancing order. Flag any pair with fewer than six of eight choosing the intended action for qualitative review. This is a triage rule, insufficient to certify human understanding. Keep raw counts, disagreements and listener familiarity with Vayrshemon. Do not set a recognition threshold for deliberate ambiguity. Have the author approve the reading in context.

**Iteration targets to measure.** With a warm local session, aim for cursor and curve feedback below 50 ms p95, a cached loop switch below 100 ms and a short local edit preview below 500 ms. Give longer neural work a cancellable job and an estimate. Measure cold and warm results separately. The measured [CPU rehearsal](../rehearsal.json) took 4.22 seconds for the 22.709-second expressive poem. That is a full render on one computer. It gives no assurance about interactive response.

**Stop and reconsider the engine** if a critical sound contrast collapses, a whisper is only a quieter voiced take, a singer changes identity at note onset, a supposedly local adjustment changes the rest of the book or trained listeners consistently hear the same intention in opposing scenes. Preserve the performance description, untouched audio and approval history when changing engines. A future voice should inherit the direction without inheriting the present model’s limitations.

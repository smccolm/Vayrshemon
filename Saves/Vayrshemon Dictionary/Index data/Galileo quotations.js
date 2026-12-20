(() => {
  const records = [["gal_review_contentare","contentare","contentare","contentare","The word which the translator’s note identifies as the mistaken rendering of contestare."],["gal_review_contestare","contestare","contestare","contestare","The source word that the note says has been mistranslated in the Latin version."],["gal_review_corum_ventum","Corum Ventum","corum ventum","corum ventum","The Latin wording for the northwest wind which Salusbury attributes to the earlier translator."],["gal_review_crepusculum","crepusculum","crepusculum","crepusculum","The Latin word for twilight, immediately glossed in English by the questioner comparing the Moon and Sun."],["gal_review_funi_del_cielo","cerca di attaccarsi alle funi del cielo","cerca di attaccarsi alle funi del cielo","cerca di attaccarsi alle funi del cielo","The Italian saying quoted before its English explanation about a man trying to catch hold of the ropes of heaven."],["gal_review_giu","all’ ingiù","all’ ingiu","all’ iÙiu","The Italian wording for downward which Salusbury contrasts with the Latin translator’s upward."],["gal_review_incitata_movetur","incitata movetur","incitata movetur","incitata movetur","The Latin wording criticised in Salusbury’s note for suggesting forceful transport as in a storm."],["gal_review_neroungna","Vn nero d’ ugna","vn nero d’ ugna","vn nero d’ ugna","The quoted Italian measure explained immediately as the black or paring of a fingernail."],["gal_review_parete_commune","Tendono le parete al commune","tendono le parete al commune","tendono le parete al commune","The Italian expression quoted in the margin to the complaint about treating other people’s inventions as common property."],["gal_review_pessum_eat","omnino pessum eat","omnino pessum eat","omnino pessum eat","The Latin rendering of the Italian phrase in the margin, understood here as going entirely to ruin."],["gal_review_quod_est","Quod est","quod est","quod est","What is in fact the case, which the speaker declines to claim he has settled by observation."],["gal_review_restino_indietro","restino indietro","restino indietro","restino indietro","The quoted Italian expression for lagging behind, explained by Salusbury through a bowling comparison."],["gal_review_sursum","sursùm","sursum","sursum","The Latin word for upward which Salusbury says reverses the author’s meaning."],["gal_review_tantum_abest","ut tantum abest","ut tantum abest","ut tantum abest","The Latin turn of phrase immediately glossed by the speaker as being so far from presenting a difficulty."],["gal_review_tempestata","tempestata","tempestata","tempestata","The word cited in Salusbury’s heraldic sense of a surface studded with small spots."],["gal_review_tempestata_si_muove","tempestata si muove","tempestata si muove","tempestata si muove","The Italian wording quoted for the motion of each layer studded with spots."],["gal_review_tempestato","tempestato","tempestato","tempestato","The word that Salusbury says the translator mistook for tempestata."],["gal_review_vadia_monte","Vadia del tutto a monte","vadia del tutto a monte","vadia del tutto a monte","The Italian expression cited for straight motion being wholly set aside in the argument."],["gal_review_ventum_libanotum","Ventum Libanotum","ventum libanotum","ventum libanotum","The other Latin wording for the wind given by Salusbury in the same corrective note."],["gal_review_vertigine","Vertigine","vertigine","vertigine","The Italian word for the turning or reeling that carries the object in this passage."]];
  const url = "../../data/language/astronomical-prose/Open the Galileo register.html";
  const query = document.getElementById("query");
  const hits = document.getElementById("galileo-hits");
  const fold = value => value.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");
  const index = records.map(row => row.slice(1).map(fold));
  function search() {
    hits.replaceChildren();
    const term = fold(query.value.trim());
    if (!term) return;
    const parts = term.split(/\s+/);
    const found = [];
    for (const [i, fields] of index.entries()) {
      if (!parts.every(part => fields.some(field => field.includes(part)))) continue;
      const head = fields.slice(0, 3);
      const rank = head.includes(term) ? 0 : head.some(field => field.startsWith(term)) ? 1 : 2;
      found.push([rank, i]);
    }
    if (!found.length) return;
    found.sort((a, b) => a[0] - b[0] || records[a[1]][1].localeCompare(records[b[1]][1]));
    const heading = document.createElement("h2");
    heading.textContent = "Galileo · Astronomy and natural philosophy";
    const list = document.createElement("ul");
    for (const [, i] of found.slice(0, 8)) {
      const [key, label, roman] = records[i];
      const item = document.createElement("li");
      const link = document.createElement("a");
      link.href = url + "#" + encodeURIComponent(key);
      link.textContent = roman + " · " + label;
      item.append(link);
      list.append(item);
    }
    hits.append(heading, list);
    if (found.length > 8) {
      const more = document.createElement("a");
      more.href = url + "?q=" + encodeURIComponent(query.value.trim());
      more.textContent = "Search the full Galileo register";
      hits.append(more);
    }
  }
  query.addEventListener("input", search);
  search();
})();
const formatPrice = value => value == null ? "Non disponible" : `${Number(value).toFixed(2)} €`;
const displayText = value => value == null || value === "" ? "Non disponible" : String(value);

function element(tag, text, className) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (className) node.className = className;
  return node;
}

function productCard(product) {
  const card = element("article", undefined, "card");
  card.append(element("span", product.category, "pill"));
  const heading = element("h3");
  const link = element("a", product.name);
  link.href = `produit.html?id=${encodeURIComponent(product.product_id)}`;
  heading.append(link);
  card.append(heading);
  card.append(element("p", product.description || "Aucune description vérifiée fournie."));
  card.append(element("p", `Prix public : ${formatPrice(product.price_eur)}`));
  if (product.affiliate_link_active) {
    const affiliate = element("a", "Voir chez le partenaire", "button");
    affiliate.href = product.affiliate_url;
    affiliate.rel = "sponsored noopener noreferrer";
    affiliate.target = "_blank";
    card.append(affiliate);
    card.append(element("p", "Lien commercial — une commission peut être perçue.", "muted"));
  } else {
    card.append(element("p", "Partenariat non activé; aucun lien affilié affiché.", "muted"));
  }
  return card;
}

async function loadCatalog() {
  const response = await fetch("data/catalog.json");
  if (!response.ok) throw new Error(`Catalogue indisponible (${response.status})`);
  return response.json();
}

async function renderCatalog() {
  const products = await loadCatalog();
  const featured = document.querySelector("#featured");
  if (featured) {
    if (!products.length) featured.append(element("p", "Aucun logiciel importé. Le catalogue de démonstration est vide : aucun produit, prix ou avis fictif."));
    products.slice(0, 3).forEach(product => featured.append(productCard(product)));
  }
  const catalog = document.querySelector("#catalog");
  if (catalog) {
    const search = document.querySelector("#search");
    const category = document.querySelector("#category");
    const count = document.querySelector("#catalog-count");
    [...new Set(products.map(product => product.category))].sort().forEach(name => {
      const option = element("option", name);
      option.value = name;
      category.append(option);
    });
    const update = () => {
      catalog.replaceChildren();
      const query = search.value.trim().toLocaleLowerCase("fr");
      const selected = products.filter(product =>
        (!category.value || product.category === category.value)
        && `${product.name} ${product.category} ${product.description}`.toLocaleLowerCase("fr").includes(query)
      );
      count.textContent = `${selected.length} logiciel(s)`;
      if (!selected.length) catalog.append(element("p", "Aucun résultat. Importez des données vérifiées pour remplir le catalogue."));
      selected.forEach(product => catalog.append(productCard(product)));
    };
    search.addEventListener("input", update);
    category.addEventListener("change", update);
    update();
  }
  const rankings = document.querySelector("#rankings");
  if (rankings) {
    const response = await fetch("data/ranking.json");
    if (!response.ok) throw new Error(`Classement indisponible (${response.status})`);
    const results = await response.json();
    if (!results.length) {
      const row = element("tr");
      const cell = element("td", "Aucune donnée vérifiée à comparer.");
      cell.colSpan = 6;
      row.append(cell);
      rankings.append(row);
    }
    results.forEach(item => {
      const row = element("tr");
      const name = element("td");
      const link = element("a", item.name);
      link.href = `produit.html?id=${encodeURIComponent(item.product_id)}`;
      name.append(link);
      row.append(name, element("td", item.category), element("td", item.score == null ? "Non disponible" : `${item.score}/100`),
        element("td", `${item.coverage_percent}%`));
      const evidenceCell = element("td");
      const details = element("details");
      details.append(element("summary", "Afficher les données utilisées"));
      const list = element("ul");
      Object.entries(item.criteria_used).forEach(([criterion, detail]) => {
        const text = `${criterion}: ${detail.observed_score_0_to_5}/5 (poids ${detail.weight}%). ${detail.evidence}`;
        const line = element("li", text);
        const evidenceLink = element("a", "Source");
        evidenceLink.href = detail.source_url;
        evidenceLink.rel = "noopener noreferrer";
        line.append(" ", evidenceLink);
        list.append(line);
      });
      if (item.missing_data.length) list.append(element("li", `Données absentes: ${item.missing_data.join(", ")}`));
      details.append(list);
      evidenceCell.append(details);
      row.append(evidenceCell,
        element("td", item.commercial_terms.commission_rate_percent == null
          ? "Non disponible" : `${item.commercial_terms.commission_rate_percent}% (${item.commercial_terms.commission_type})`));
      const source = element("td");
      const sourceLink = element("a", "Consulter");
      sourceLink.href = item.source_url || "#";
      sourceLink.rel = "noopener noreferrer";
      source.append(sourceLink);
      row.append(source);
      rankings.append(row);
    });
  }
  const detail = document.querySelector("#product-detail");
  if (detail) {
    const id = new URLSearchParams(location.search).get("id");
    const product = products.find(item => item.product_id === id);
    if (!product) {
      detail.append(element("p", "Produit introuvable dans le catalogue."));
      return;
    }
    detail.append(element("span", product.category, "pill"), element("h1", product.name));
    detail.append(element("p", product.description || "Aucune description vérifiée fournie."));
    const facts = [
      ["Prix public", formatPrice(product.price_eur)],
      ["Éditeur", displayText(product.merchant_name)],
      ["Conditions d'éligibilité", displayText(product.eligibility_conditions)],
      ["Paiement", displayText(product.payment_terms)],
      ["Pays acceptés", displayText(product.accepted_countries)],
      ["Commission", product.commission_rate == null ? "Non disponible" : `${product.commission_rate}% · ${product.commission_type}`],
      ["Durée de commission", product.commission_duration_months == null ? "Non disponible" : `${product.commission_duration_months} mois`],
      ["Vérifié le", displayText(product.observed_at)],
    ];
    const list = element("dl", undefined, "facts");
    facts.forEach(([label, value]) => list.append(element("dt", label), element("dd", value)));
    detail.append(list);
    const source = element("a", "Source des informations");
    source.href = product.source_url;
    source.rel = "noopener noreferrer";
    detail.append(source);
    const official = element("a", "Site officiel");
    official.href = product.official_site_url;
    official.rel = "noopener noreferrer";
    detail.append(element("p"), official);
    if (product.affiliate_program_url) {
      const program = element("a", "Conditions du programme partenaire");
      program.href = product.affiliate_program_url;
      program.rel = "noopener noreferrer";
      detail.append(element("p"), program);
    }
    if (product.commission_source_url) {
      const commissionSource = element("a", "Source des conditions de commission");
      commissionSource.href = product.commission_source_url;
      commissionSource.rel = "noopener noreferrer";
      detail.append(element("p"), commissionSource);
    }
    if (product.affiliate_link_active) {
      const affiliate = element("a", "Visiter le partenaire", "button");
      affiliate.href = product.affiliate_url;
      affiliate.target = "_blank";
      affiliate.rel = "sponsored noopener noreferrer";
      detail.append(element("p"), affiliate);
      detail.append(element("p", "Lien commercial : une commission peut être perçue.", "notice"));
    } else {
      detail.append(element("p", "Aucun lien affilié actif. L'autorisation du programme n'est pas enregistrée.", "notice"));
    }
  }
}

renderCatalog().catch(error => {
  document.querySelectorAll("#featured, #catalog, #rankings, #product-detail").forEach(target =>
    target.append(element("p", `Erreur de chargement : ${error.message}`))
  );
});

<%--
  This is the main part of our Themes
  It's in a separate file so it can be shared

  Note that it's included using the include-syntax, not as a web-control. 
  This is important, because otherwise Dnn won't detect the panes in here
--%>

<%@ Control language="C#" AutoEventWireup="false" Explicit="True" Inherits="DotNetNuke.UI.Skins.Skin" %>
<!--#include file="register.ascx"-->

<a class="visually-hidden-focusable" rel="nofollow" href="#to-shine-page-main"><%= LocalizeString("SkipLink.MainContent") %></a>
<nav id="to-shine-page-navigation" class="navbar navbar-expand-lg bg-white">
  <div class="container">
    <a class="navbar-brand" href="<%= DotNetNuke.Common.Globals.NavigateURL(PortalController.Instance.GetCurrentPortalSettings().HomeTabId) %>" title="<%= PortalSettings.Current.PortalName %>">
      <img alt="Logo" class="logo img-fluid" src="<%=SkinPath%>images/logo.svg">
    </a>
    <button class="navbar-toggler" type="button" data-bs-toggle="offcanvas" data-bs-target="#offcanvasNavbar">
      <span class="navbar-toggler-icon"></span>
    </button>

    <div class="offcanvas offcanvas-start border-0" id="offcanvasNavbar" tabindex="-1" >
      <div class="offcanvas-header">
        <a class="navbar-brand" href="<%= DotNetNuke.Common.Globals.NavigateURL(PortalController.Instance.GetCurrentPortalSettings().HomeTabId) %>" title="<%= PortalSettings.Current.PortalName %>">
          <img alt="Logo" class="logo img-fluid" src="<%=SkinPath%>images/logo.svg">
        </a>
        <button type="button" class="btn-close text-reset" data-bs-dismiss="offcanvas"></button>
      </div>
      <div class="offcanvas-body">
        <div class="d-flex flex-column justify-content-end align-items-end flex-grow-1">
          <div class="d-none d-lg-block">
            <dnn:MENU MenuStyle="nav/main" NodeSelector="<%# NavNodeSelector %>" runat="server" />
          </div>

          <div class="d-block d-lg-none w-100">
            <dnn:MENU MenuStyle="nav/main-mobile" NodeSelector="*,0,6" runat="server" />
          </div>

          <div class="d-flex align-items-center order-lg-first">
            <%
            if(LocaleController.Instance.GetLocales(PortalSettings.Current.PortalId).Count() > 1) {
            %>
              <ToSic:languagenavigation runat="server" Languages="fr-FR:FR,en-US:EN,es-ES:ES,pt-BR:PT,ru-RU:RU,zh-CN:ZH,ar-SA:AR,fa-IR:FA" />
            <%
            }
            %> 
            <%
            if (Request.IsAuthenticated) {
            %>
              <a href="?ctl=logoff" Title="<%= LocalizeString("Logoff.Tooltip") %>" class="to-shine-login" target="_self">
                <svg version="1.1" id="Ebene_1" xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" x="0px" y="0px"
                  viewBox="0 0 12.2 14.5" style="enable-background:new 0 0 12.2 14.5;" xml:space="preserve">
                <g>
                  <path d="M12.2,8.8v4.4c0,0.7-0.6,1.3-1.3,1.3H1.3c-0.7,0-1.3-0.6-1.3-1.3V8.8c0-0.7,0.6-1.3,1.3-1.3H2V4.7c0-2.3,1.8-4.2,4.1-4.2
                    s4.2,1.9,4.2,4.2v0.4c0,0.4-0.3,0.7-0.7,0.7H8.8c-0.4,0-0.7-0.3-0.7-0.7V4.7c0-1.1-0.9-2-2-2c-1.1,0-1.9,0.9-1.9,2v2.8h6.8
                    C11.7,7.5,12.2,8.1,12.2,8.8z"/>
                </g>
                </svg>
              </a>
            <%
            } else {
            %>        
              <a href="?ctl=login" Title="<%= LocalizeString("Login.Tooltip") %>" class="to-shine-login" target="_self">
                <svg version="1.1" id="Lock" xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" x="0px" y="0px"
                  viewBox="0 0 12.2 14" style="enable-background:new 0 0 12.2 14;" xml:space="preserve">
                  <g>
                    <path d="M12.2,7.4v5.2c0,0.7-0.6,1.3-1.3,1.3H1.3C0.6,14,0,13.4,0,12.7V7.4c0-0.7,0.6-1.3,1.3-1.3H2v-2C2,1.9,3.8,0,6.1,0
                      s4.2,1.9,4.2,4.2v2h0.7C11.7,6.1,12.2,6.7,12.2,7.4z M8.1,4.2c0-1.1-0.9-2-2-2s-2,0.9-2,2v2h3.9V4.2z"/>
                  </g>
                </svg>
              </a>
            <%
            }
            %> 
          </div>
        </div>
        
      </div>
    </div>
  </div>
</nav>

<div id="to-shine-page-header-pane" class="container-xxl px-0 <%= (HeaderPane.Attributes["class"] ?? "").Contains("DNNEmptyPane") ? "to-shine-header-pane-empty" : "" %>">
  <div id="HeaderPane" runat="server" containertype="G" containername="2shineBS5" containersrc="fullwidthWithoutPadding.ascx"></div>
</div>
<main id="to-shine-page-main">
  <%
  if(ShowBreadcrumb){
  %>
    <div class="to-shine-page-breadcrumb" aria-label="breadcrumb">
      <div class="container py-2">
        <a class="to-shine-page-breadcrumb-link to-shine-page-breadcrumb-home" aria-current="page" href="<%= DotNetNuke.Common.Globals.NavigateURL(PortalSettings.HomeTabId) %>"><%= LocalizeString("Home.Text") %></a>
        <span>&nbsp;&rsaquo;&nbsp;</span><span class="to-shine-page-breadcrumb-trigger display-inline display-md-none"><a aria-current="page">...</a></span>
        <dnn:BREADCRUMB ID="SkinBreadcrumb" runat="server" aria-current="page" Separator="<span>&nbsp;&rsaquo;&nbsp;</span>" CssClass="to-shine-page-breadcrumb-link" RootLevel="0" />
      </div>		
    </div>
  <%
  }
  %>
  <% 
  if(ShowSidebarNavigation) {
  %>
  <div class="container">
    <div class="row">
      <div class="col-xs-12 col-lg-9 order-lg-2 ly-col-contentpane">
  <%
  }
  %>
        <div id="ContentPane" runat="server" containertype="G" containername="2shineBS5" containersrc="default.ascx"></div>
  <% 
  if(ShowSidebarNavigation) {
  %>        
      </div>
      <div class="col-xs-12 col-lg-3 order-lg-1 ly-col-leftpane">
        <div id="to-shine-nav-sub" class="d-none d-sm-block">  
          <dnn:MENU MenuStyle="nav/sub" NodeSelector="+0,0,2" runat="server" />
        </div>
      </div>
    </div>
  </div>
  <%
  }
  %>
  <a id="to-shine-to-top" href="#" title="<%= LocalizeString("ToTop.Text") %>" rel="nofollow">
    <svg xmlns="http://www.w3.org/2000/svg" width="19.032" height="20.034" viewBox="0 0 19.032 20.034">
      <g id="Group_2" data-name="Group 2" transform="translate(-1055.984 -551.276)">
        <path id="Path_2" data-name="Path 2" d="M8.1,16.2,0,8.1,8.1,0" transform="translate(1073.602 552.69) rotate(90)" fill="none" stroke="#fff" stroke-linecap="round" stroke-width="2"/>
        <line id="Line_1" data-name="Line 1" y2="17.599" transform="translate(1065.481 552.711)" fill="none" stroke="#fff" stroke-linecap="round" stroke-width="2"/>
      </g>
    </svg>
  </a>
</main>
<footer id="to-shine-page-footer">
  <div class="container py-4 d-flex justify-content-md-between flex-column flex-md-row text-white">
    <ul class="to-shine-footer-address" itemscope itemtype="http://schema.org/LocalBusiness">
      <li>
        <strong itemprop="name">Argumentum</strong>
      </li>
      <li>
        <span itemprop="address" itemscope itemtype="http://schema.org/PostalAddress">
          <span itemprop="streetAddress">5B rue Martel</span>,
          <span itemprop="postalCode">75010</span>
          <span itemprop="addressLocality">Paris</span>,
          <span itemprop="addressCountry">France</span>
        </span>
      </li>
        <li><a href="tel:+33689156807" dir="ltr" style="white-space:nowrap;">+33 6 89 15 68 07</a></li>
      <li>
        <span data-madr1="contact" data-madr2="argumentum" data-madr3="games" data-linktext=""></span>
      </li>
    </ul>
    <div class="to-shine-footer-imprint">
        <dnn:login id="DnnLogin" cssclass="to-shine-page-login d-none d-lg-inline-flex" rel="nofollow" runat="server" />
        <%-- 
          Terms and Privacy Links are set in "Site Settings" > "Site Behavior"
        --%>
        <a href="<%= LegalUrl("terms") %>" title="<%= LocalizeString("Imprint.Text") %>"><%= LocalizeString("Imprint.Text") %></a> | 
        <a href="<%= LegalUrl("privacy") %>" title="<%= LocalizeString("Privacy.Text") %>"><%= LocalizeString("Privacy.Text") %></a>
    </div>
  </div>
</footer>

<!-- include files -->
<dnn:DnnCssInclude runat="server" FilePath="dist/dnn-default.min.css" Priority="99" PathNameAlias="SkinPath" HtmlAttributesAsString="rel:'stylesheet preload', as:'style'" />
<dnn:DnnCssInclude ID="ThemeCss" runat="server" FilePath="dist/theme.min.css" Priority="100" PathNameAlias="SkinPath" HtmlAttributesAsString="rel:'stylesheet preload', as:'style'" />
<dnn:DnnJsInclude runat="server" FilePath="dist/lib/bootstrap.bundle.min.js" ForceProvider="DnnFormBottomProvider" Priority="100" PathNameAlias="SkinPath" HtmlAttributesAsString="defer, async" />
<dnn:DnnJsInclude runat="server" FilePath="dist/theme.min.js" ForceProvider="DnnFormBottomProvider" Priority="130" PathNameAlias="SkinPath" HtmlAttributesAsString="defer, async" />

<dnn:DnnCssExclude runat="server" Name="dnndefault" />
<script runat="server">

  protected bool IsHome = false;

  // RTL cultures (ar-SA, fa-IR) get the mirrored stylesheet; DNN already emits dir="rtl" on <html> for them.
  // NB: Thread.CurrentCulture is the request-resolved culture (same source as the <html lang> attribute).
  // PortalSettings.CultureCode was measured to return the portal default (fr-FR) for /en — wrong source.
  protected bool IsRtl
  {
    get { return System.Threading.Thread.CurrentThread.CurrentCulture.TextInfo.IsRightToLeft; }
  }

  // #2472: /terms and /privacy are DNN core routes, not tabs, and they answer under every culture
  // prefix (/en/terms, /ar/privacy...). A literal "/terms" always lands on the default language, so
  // the target starts from the home URL, which carries the visitor's prefix - the navbar logo
  // serves that same URL.
  protected string LegalUrl(string route)
  {
    return DotNetNuke.Common.Globals.NavigateURL(PortalSettings.HomeTabId).TrimEnd('/') + "/" + route;
  }

  protected override void OnLoad(EventArgs e)
  {
    base.OnLoad(e);
    AttachCustomHeader("<meta name='viewport' content='width=device-width, initial-scale=1, shrink-to-fit=no' />");

    var portal = DotNetNuke.Entities.Portals.PortalSettings.Current;
    IsHome = portal.HomeTabId == portal.ActiveTab.TabID;

    // RTL switch — NB: assigned here, not via <% if %> in markup: code-render blocks do not gate
    // server controls (measured: both DnnCssInclude branches rendered on every page).
    ThemeCss.FilePath = IsRtl ? "dist/theme.rtl.min.css" : "dist/theme.min.css";

    // Set various FavIcon and Icon headers according to best practices
    // The next line is disabled by default, because it requires RazorBlade to be installed.
    // How to install RazorBlade 3: https://azing.org/dnn-community/r/zbh8JC5T
    // How to create best-practice FavIcons: https://azing.org/dnn-community/r/UhgWJbxh
    // ToSic.Razor.Blade.HtmlPage.AddIconSet(SkinPath + "favicon.png");
  }
  protected void AttachExternalCSS(string CSSPath) { AttachCustomHeader("<link type='text/css' rel='stylesheet' href='" + CSSPath + "' />"); }
  protected void AttachExternalJS(string JSPath) { AttachCustomHeader("<script type='text/javascript' src='" + JSPath + "'></scr" + "ipt>"); }
  protected void AttachCustomHeader(string CustomHeader) { HtmlHead HtmlHead = (HtmlHead)Page.FindControl("Head"); if ((HtmlHead != null)) { HtmlHead.Controls.Add(new LiteralControl(CustomHeader));	}	}

  protected string LocalizeString(string key)
  {
      return CultureString(key) ?? Localization.GetString(key, ResourceFilePath);
  }

  // #1946: the culture file is named EXPLICITLY, never through the culture-name overload.
  // Measured on preprod 2026-10-24: /en resolves CurrentUICulture.Name to "en-US", yet
  // Localization.GetString(key, "…/2shine.resx", "en-US") reads the invariant base file and never
  // 2shine.en-US.resx — DNN normalizes a culture that is not a registered portal language
  // (en-US has no PortalLocalization row on portal 1; the 7 other cultures do) to the invariant
  // culture. Markers planted in 2shine.en-US.resx never reached /en; the same markers planted in
  // the base file did. Every lookup below therefore names the culture file, and a key missing from
  // it yields nothing instead of falling back to the base file — the base file carries the English
  // strings, so that fallback is exactly how the French page ended up serving English meta.
  private const string ResxRoot = "~/Portals/_default/Skins/2shineBS5/App_LocalResources/2shine";
  private static string CultureResourceFile
  {
    get
    {
      var culture = System.Threading.Thread.CurrentThread.CurrentUICulture.Name;
      return string.IsNullOrEmpty(culture) ? ResxRoot + ".resx" : ResxRoot + "." + culture + ".resx";
    }
  }
  private static string CultureString(string key)
  {
    try
    {
      var s = Localization.GetString(key, CultureResourceFile);
      return (string.IsNullOrWhiteSpace(s) || s == key) ? null : s;
    }
    catch { return null; }
  }

  // #1946: localize the already-served meta description/keywords from the skin resx
  // (keys Meta.Description / Meta.Keywords). Replaces only values the page already serves —
  // a page without a description keeps none. fr-FR carries no Meta.* keys on purpose (its pages
  // serve native meta from Tabs.138 / PortalLocalization), so CultureString returns nothing there.
  // #2586 W2-82: per-tab description. OnPreRender asks for Meta.Description.Tab<TabID> first
  // (one per sub-page, in the 7 non-fr culture files) and falls back to Meta.Description —
  // the home text — so a tab without its own key keeps serving what it served before.
  protected override void OnPreRender(EventArgs e)
  {
    base.OnPreRender(e);
    LocalizeMetaTag("description", "Meta.Description.Tab" + PortalSettings.ActiveTab.TabID, "Meta.Description");
    LocalizeMetaTag("keywords", "Meta.Keywords");
    EmitLanguageAlternates();
    LocalizeBreadcrumb();
  }

  // #458 hreflang: this DNN emits no <link rel="alternate" hreflang> and no canonical at all —
  // measured 2026-10-25 on 20 routes (preprod + prod), 0 occurrence, and none compiled in the
  // webroot or in any bin assembly (only AngleSharp.dll carries the string). There is no emitter
  // to switch on, so the skin emits it.
  //
  // The language set is DERIVED FROM THE PORTAL (LocaleController.GetLocales reads
  // PortalLocalization), never from the visible switcher's Languages="…" attribute: that attribute
  // lists 5 cultures because zh/ar/fa stay gated on the selector until the minimal chrome ships,
  // while all 8 cultures are served. hreflang instructs crawlers; the selector serves visitors —
  // two surfaces, two populations, and pinning the alternates to the menu would under-declare the
  // site by three cultures.
  //
  // canonical = the request's own path, query removed (RawUrl first; GetLeftPart supplies the
  // authority and the fallback path). On a BARE TAB VIEW it is replaced below by the current
  // culture's composed URL, giving one canonical casing/trailing-slash form per page. A canonical
  // built from tab+culture on a parameterised view would name the LIST: articles render on the
  // same tab at /actus/details/<slug> (measured on the prod links, review on #1989), so detail
  // views always keep the request path and never get a tab-canonical.
  //
  // alternates/x-default: BARE TAB VIEW ONLY. A slug has no translation, so an alternate on a
  // detail view could only point back at the list — dishonest to crawlers. The bare-view test
  // compares the request path with the current culture's composed URL, case-insensitively (DNN
  // serves /Actus and /actus alike) and ignoring one optional trailing slash (/en and /en/ are the
  // same bare view; measured 2026-10-26: the unnormalised comparison emitted no alternates on /en).
  //
  // #2812: the ONE detail view whose address is translated is a fallacy or virtue page: its key is
  // the same in every culture, and each culture serves it at <its tab URL>/pk/<key> (measured
  // 2027-01-01 on the served site: /Sophismes/pk/1045 and /Vertus/pk/1 answer 200 in the 8
  // languages). Such a view gets what a bare view gets, each URL carrying the key: the composed
  // canonical and one alternate per culture. FichePart tells it from any other detail view.
  //
  // Per-culture URLs are COMPOSED FROM THE CULTURAL ALIAS ROWS (PortalAlias.CultureCode), never
  // from NavigateURL(…culture…): #1991 measured that with portal content localization DISABLED,
  // NavigateURL returns NEUTRAL URLs, so the 8 alternates would collapse onto one. The alias rows
  // serve the 8 cultures in BOTH states of that flag (measured, #1991), so they are the
  // flag-independent anchor. The ONE NavigateURL call uses the
  // DEFAULT culture: the default culture never needs a /<culture> prefix, so its URL is the
  // neutral tab path under either state of the flag; every culture's URL is then
  // scheme://<its alias host+path><neutral tab path>.
  private bool _alternatesEmitted;
  private void EmitLanguageAlternates()
  {
    try
    {
      if (_alternatesEmitted) { return; }

      var portal = DotNetNuke.Entities.Portals.PortalSettings.Current;
      var locales = LocaleController.Instance.GetLocales(portal.PortalId);
      if (locales == null || locales.Count < 2) { return; }   // nothing to alternate on a single-culture portal

      var head = Page.FindControl("Head") as HtmlHead;
      if (head == null) { return; }
      _alternatesEmitted = true;

      // canonical: the request's own path, query removed — unconditional, so detail views keep a
      // correct canonical even where the alternates below are withheld.
      // Request.Url carries the INTERNAL rewritten path on this portal (measured 2026-10-26:
      // /actus served Request.Url = /Default.aspx) — the URL the client asked for lives in
      // Request.RawUrl. Compose authority + RawUrl minus query; fall back to Request.Url's path
      // if RawUrl is empty.
      var raw = Request.RawUrl ?? "";
      var queryAt = raw.IndexOf('?');
      if (queryAt >= 0) { raw = raw.Substring(0, queryAt); }
      var requestPath = raw.Length > 0
        ? Request.Url.GetLeftPart(UriPartial.Authority) + raw
        : Request.Url.GetLeftPart(UriPartial.Path);
      var marker = new System.Text.StringBuilder();
      // Keep the request-path canonical ready for every early exit below; a bare view replaces it
      // with its composed form once currentUrl is known.
      marker.Append("<link rel=\"canonical\" href=\"").Append(requestPath).Append("\" />\n");

      var defaultLanguage = portal.DefaultLanguage;

      // cultural alias rows only: a row with no CultureCode never defines a culture-specific URL.
      // #2435: SEVERAL rows may carry ONE culture — measured on the served production base (W2-26,
      // 29/11): fr-FR sits on the primary alias AND on a dev-host row added on 2026-11-20. The
      // former "last row wins" assignment let the dev row take fr-FR and x-default, so 7 alternates
      // out of 8 announced a host that does not resolve from outside. The choice no longer depends
      // on the enumeration order (which is NOT established — the core source is not in this
      // repository): among the rows of one culture, prefer the one on the REQUEST'S host, then the
      // primary alias, then the first encountered. A request on the dev host keeps the dev row for
      // its own culture (derived contract case of W2-26) — the dev row is neither removed nor
      // special-cased.
      var aliases = DotNetNuke.Entities.Portals.PortalAliasController.Instance
        .GetPortalAliasesByPortalId(portal.PortalId);
      var requestAuthority = Request.Url.Authority;
      var aliasByCulture = new System.Collections.Generic.Dictionary<string, DotNetNuke.Entities.Portals.PortalAliasInfo>(
        StringComparer.OrdinalIgnoreCase);
      var aliasRankByCulture = new System.Collections.Generic.Dictionary<string, int>(
        StringComparer.OrdinalIgnoreCase);
      foreach (var alias in aliases)
      {
        if (string.IsNullOrWhiteSpace(alias.CultureCode)) { continue; }
        var rank = AliasRank(alias, requestAuthority);
        int held;
        if (!aliasRankByCulture.TryGetValue(alias.CultureCode, out held) || rank < held)
        {
          aliasRankByCulture[alias.CultureCode] = rank;
          aliasByCulture[alias.CultureCode] = alias;
        }
      }

      // the neutral tab path, anchored on the default culture's URL (see comment above); on any
      // missing anchor the canonical is still emitted — never a wrong alternate set
      if (defaultLanguage == null) { head.Controls.Add(new LiteralControl(marker.ToString())); return; }
      DotNetNuke.Entities.Portals.PortalAliasInfo defaultAlias;
      if (!aliasByCulture.TryGetValue(defaultLanguage, out defaultAlias))
      {
        head.Controls.Add(new LiteralControl(marker.ToString())); return;
      }
      var neutralUrl = DotNetNuke.Common.Globals.NavigateURL(
        portal.ActiveTab.TabID, portal.ActiveTab.IsSuperTab, portal, "", defaultLanguage, new string[0]);
      if (string.IsNullOrWhiteSpace(neutralUrl)) { head.Controls.Add(new LiteralControl(marker.ToString())); return; }
      var tabPath = neutralUrl.StartsWith("http", StringComparison.OrdinalIgnoreCase)
        ? new Uri(neutralUrl).AbsolutePath
        : neutralUrl;

      var scheme = Request.Url.Scheme;
      var current = System.Threading.Thread.CurrentThread.CurrentCulture.Name;
      var alternates = new System.Text.StringBuilder();
      // #2812: the same composed URL, by culture, for the fiche view (the bare view keeps the block
      // built in the loop).
      var urlByCulture = new System.Collections.Generic.Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
      string currentUrl = null, defaultUrl = null;
      var emitted = 0;

      foreach (var culture in locales.Keys.OrderBy(k => k, StringComparer.OrdinalIgnoreCase))
      {
        DotNetNuke.Entities.Portals.PortalAliasInfo alias;
        if (!aliasByCulture.TryGetValue(culture, out alias)) { continue; }   // no alias row: never invent a URL

        var url = scheme + "://" + alias.HTTPAlias + tabPath;
        alternates.Append("<link rel=\"alternate\" hreflang=\"").Append(culture)
                  .Append("\" href=\"").Append(url).Append("\" />\n");
        urlByCulture[culture] = url;
        emitted++;

        if (string.Equals(culture, current, StringComparison.OrdinalIgnoreCase)) { currentUrl = url; }
        if (string.Equals(culture, defaultLanguage, StringComparison.OrdinalIgnoreCase)) { defaultUrl = url; }
      }

      // bare tab view = the request path IS the current culture's composed URL (query removed,
      // case and one optional trailing slash aside). On a detail view (/actus/details/<slug>) the
      // paths differ: request-path canonical only. NB: TrimEnd strips a root "/" too ("/".TrimEnd('/')
      // == "") - equality at the root holds because both sides are full URLs (authority + path),
      // never a lone path.
      // #131 (P23-56): BOTH SIDES ARE DECODED before they are compared. IIS hands the request path
      // decoded (served canonical of /Règles: "/Règles"), while Uri.AbsolutePath percent-encodes
      // every non-ASCII character ("/Règles" -> "/R%C3%A8gles"; measured 2026-11-30 on .NET
      // Framework and on .NET 8). The equality therefore failed on each accented tab: /Règles and
      // /Téléchargements, the only two, served 0 alternate in the 8 languages while the 14 other
      // pages served 9. Decoding both sides keeps the comparison true whatever form either
      // side arrives in.
      var normalizedRequestPath = DecodedForComparison(requestPath.TrimEnd('/'));
      var normalizedCurrentUrl = currentUrl == null ? null : DecodedForComparison(currentUrl.TrimEnd('/'));
      var bareView = normalizedCurrentUrl != null
        && string.Equals(normalizedRequestPath, normalizedCurrentUrl, StringComparison.OrdinalIgnoreCase);
      var canonicalUrl = bareView ? currentUrl : requestPath;
      // #2812: a fiche view (the current culture's tab URL + /pk/<key>) has ONE address per
      // culture, so it takes the composed canonical too, key included: the lower-case form of the
      // request is then declared a duplicate of that one form, as /actus is of /Actus. The root key
      // (/pk/0, the bare page itself) gets an EMPTY part, so it takes the bare view's URLs. The part
      // is ASCII by construction (FichePart), so no decoded text is ever written as a URL.
      // The gate is on the two encyclopedia tabs alone (IsEncyclopediaTab): any other tab ignores
      // the segment, and would otherwise announce alternates for an address of its own.
      var fichePart = IsEncyclopediaTab ? FichePart(normalizedRequestPath, normalizedCurrentUrl) : null;
      var ficheView = fichePart != null;
      if (ficheView) { canonicalUrl = currentUrl + fichePart; }
      if (bareView || ficheView)
      {
        // Replace the fallback emitted above, so every path emits exactly one canonical.
        marker.Clear();
        marker.Append("<link rel=\"canonical\" href=\"").Append(canonicalUrl).Append("\" />\n");
      }

      if (bareView && emitted >= 2)
      {
        marker.Append(alternates.ToString());
        // x-default: the portal's default language (decision 2 of #458).
        if (defaultUrl != null)
        {
          marker.Append("<link rel=\"alternate\" hreflang=\"x-default\" href=\"").Append(defaultUrl).Append("\" />\n");
        }
      }
      else if (ficheView && emitted >= 2)
      {
        // One alternate per culture, each carrying the key; same culture order as the bare view.
        foreach (var culture in urlByCulture.Keys.OrderBy(k => k, StringComparer.OrdinalIgnoreCase))
        {
          marker.Append("<link rel=\"alternate\" hreflang=\"").Append(culture)
                .Append("\" href=\"").Append(urlByCulture[culture]).Append(fichePart).Append("\" />\n");
        }
        // x-default: the portal's default language (decision 2 of #458), key included.
        if (defaultUrl != null)
        {
          marker.Append("<link rel=\"alternate\" hreflang=\"x-default\" href=\"").Append(defaultUrl).Append(fichePart).Append("\" />\n");
        }
      }

      head.Controls.Add(new LiteralControl(marker.ToString()));
    }
    catch { /* SEO only: never break the page on it */ }
  }

  // #2435: rank of an alias row among the rows that carry the SAME culture — lower wins, and an
  // equal rank keeps the row already chosen (the first encountered). Two tiers crossed with the
  // primary flag: 0 = on the request's host and primary, 1 = on the request's host, 2 = primary
  // elsewhere, 3 = anything else. A rank, not a flag: "on the request's host" outranks "primary",
  // but "primary" outranks an unrelated row — the order of the 29/11 coordination decision.
  private static int AliasRank(DotNetNuke.Entities.Portals.PortalAliasInfo alias, string requestAuthority)
  {
    var tier = string.Equals(AliasAuthority(alias.HTTPAlias), requestAuthority, StringComparison.OrdinalIgnoreCase)
      ? 0
      : 2;
    return alias.IsPrimary ? tier : tier + 1;
  }

  // #131 (P23-56): one path, one form, for the bare-view and fiche comparisons only -- never for a
  // URL that is written to the page. Percent-escapes are decoded once ("/R%C3%A8gles" and "/Règles" are the same
  // path), then the text is put in the composed Unicode form (a browser sends composed characters;
  // a tab name pasted elsewhere may be stored decomposed -- SUPPOSED, not measured: it costs
  // nothing and guards the same equality).
  private static string DecodedForComparison(string value)
  {
    return Uri.UnescapeDataString(value).Normalize();
  }

  // host[:port] of an alias row. DNN stores HTTPAlias without a scheme, optionally followed by a
  // path for a culture-scoped row ("www.example.org/en", W2-26) — the path is not the host.
  private static string AliasAuthority(string httpAlias)
  {
    if (string.IsNullOrWhiteSpace(httpAlias)) { return ""; }
    var value = httpAlias.Trim();
    var schemeAt = value.IndexOf("://", StringComparison.Ordinal);
    if (schemeAt >= 0) { value = value.Substring(schemeAt + 3); }
    var slashAt = value.IndexOf('/');
    return slashAt >= 0 ? value.Substring(0, slashAt) : value;
  }

  // #2812: the key part of a fiche request (/pk/1045), or null when the request is not a fiche
  // view. The request path must be the current culture's composed tab URL followed by /pk/<key>,
  // compared like the bare view (the two decoded forms, case-insensitively). The key obeys the
  // rule of the page itself (AppCode/Encyclopedia/EntryPage.cs, IsKey): digits only, at most 9,
  // "0" or no leading zero, so that one page keeps one address ("0100" and "+100" are not keys).
  // The name "pk" is matched case-insensitively because the site serves /PK/1045 and /pk/1045
  // alike (measured 2027-01-01); the part returned is always the lower-case form, so the URLs
  // composed from it exist in ONE form. Anything else returns null and keeps the request-path
  // canonical without any alternate: an article (/actus/details/<slug>), a key the page refuses
  // (/pk/0100), more than the key (/pk/1045/extra), or another tab's path. The part is ASCII by
  // construction, so nothing decoded is ever written to the page as a URL.
  // The key "0" is the root entry: the page serves it as the bare page itself (measured
  // 2027-01-01: /en/Sophismes/pk/0 has the title, the description and the breadcrumb of
  // /en/Sophismes). Its part is therefore empty, and the request takes the bare view's canonical
  // address and alternates: one content keeps one set, instead of a second one under /pk/0.
  private static string FichePart(string normalizedRequestPath, string normalizedCurrentUrl)
  {
    if (normalizedCurrentUrl == null
      || normalizedRequestPath.Length <= normalizedCurrentUrl.Length
      || normalizedRequestPath[normalizedCurrentUrl.Length] != '/'
      || !string.Equals(normalizedRequestPath.Substring(0, normalizedCurrentUrl.Length), normalizedCurrentUrl, StringComparison.OrdinalIgnoreCase))
    {
      return null;
    }
    var match = FicheAddress.Match(normalizedRequestPath.Substring(normalizedCurrentUrl.Length));
    return match.Success ? (match.Groups[1].Value == "0" ? "" : "/pk/" + match.Groups[1].Value) : null;
  }

  private static readonly System.Text.RegularExpressions.Regex FicheAddress =
    new System.Text.RegularExpressions.Regex(@"^/pk/(0|[1-9][0-9]{0,8})$", System.Text.RegularExpressions.RegexOptions.IgnoreCase | System.Text.RegularExpressions.RegexOptions.Compiled);

  // #2812: the two tabs the fiche pages live on -- 173 (the fallacies, /Sophismes) and 174 (the
  // virtues, /Vertus): the tabid=173 and tabid=174 of the served site (measured 2027-01-01). They
  // are the only ones that read /pk/<key>: on any other tab the page ignores the segment
  // (/en/Actus/pk/1045 answers the news list, measured 2027-01-01), so its address must keep what
  // it has today -- a canonical of its own and no alternate -- instead of getting a set of nine.
  private const int FallaciesTabId = 173;
  private const int VirtuesTabId = 174;

  private static bool IsEncyclopediaTab
  {
    get
    {
      var portal = DotNetNuke.Entities.Portals.PortalSettings.Current;
      var tab = portal == null ? null : portal.ActiveTab;
      return tab != null && (tab.TabID == FallaciesTabId || tab.TabID == VirtuesTabId);
    }
  }

  // #458: the breadcrumb's node label is DNN's page name — Tabs.TabName, i.e. the internal FRENCH
  // name — served as-is in every culture (measured 2026-11-03 on preprod: 4/32 nodes matched their
  // menu label, and those 4 were the French control). The menu already serves a translated label
  // from the skin resx (Menu.Tab<id>.Text, #1946). Both now read the SAME key through the SAME
  // loader, so one store feeds the two: no page duplication, no second vocabulary to drift.
  // Only the label text is rewritten, inside the markup the DNN control already built; element
  // structure, order, classes and schema.org attributes are untouched. A missing key (fr-FR carries
  // none on purpose) leaves the served label byte-for-byte identical — that is the French control.
  // The control's own name resolver is left alone: it reads <TabPath>.String from GlobalResources,
  // which has no en-US file here, so English would have to live in the base file shared by all
  // cultures — the en-US -> invariant normalization measured in #1962 makes that a leak.
  private void LocalizeBreadcrumb()
  {
    try
    {
      var crumb = FindControl("SkinBreadcrumb") as DotNetNuke.UI.Skins.Controls.BreadCrumb;
      if (crumb == null || crumb.UseTitle) { return; }

      var literal = crumb.FindControl("lblBreadCrumb") as System.Web.UI.WebControls.Literal;
      if (literal == null || string.IsNullOrEmpty(literal.Text)) { return; }

      var crumbs = PortalSettings.ActiveTab.BreadCrumbs;
      var first = int.Parse(crumb.RootLevel, System.Globalization.CultureInfo.InvariantCulture);
      var nodes = crumbs.Count - first;
      if (nodes <= 0 || nodes > crumbs.Count) { return; }

      var matches = System.Text.RegularExpressions.Regex.Matches(
        literal.Text,
        "<span itemprop=\"name\">(.*?)</span>",
        System.Text.RegularExpressions.RegexOptions.Singleline);
      // A negative RootLevel makes the control prepend a root node, and its getter normalizes that
      // to "0" — so the rendered count is the only signal. Anything but an exact match is left alone.
      if (matches.Count != nodes) { return; }

      // Rewrite from the last node backwards: every edit then sits above the indices still to use.
      var sb = new System.Text.StringBuilder(literal.Text);
      for (var i = matches.Count - 1; i >= 0; i--)
      {
        var tab = (DotNetNuke.Entities.Tabs.TabInfo)crumbs[first + i];
        var label = CultureString("Menu.Tab" + tab.TabID + ".Text");
        if (string.IsNullOrWhiteSpace(label)) { continue; }
        var name = matches[i].Groups[1];
        sb.Remove(name.Index, name.Length);
        sb.Insert(name.Index, System.Web.HttpUtility.HtmlEncode(label));
      }
      literal.Text = sb.ToString();
    }
    catch { /* chrome only: never break the page on it */ }
  }

  private void LocalizeMetaTag(string metaName, string resxKey, string fallbackKey = null)
  {
    try
    {
      var head = Page.FindControl("Head") as HtmlHead;
      if (head == null) { return; }
      foreach (System.Web.UI.Control c in head.Controls)
      {
        var meta = c as HtmlMeta;
        if (meta == null || !string.Equals(meta.Name, metaName, StringComparison.OrdinalIgnoreCase)) { continue; }
        if (string.IsNullOrWhiteSpace(meta.Content)) { continue; }
        var s = CultureString(resxKey);
        if (string.IsNullOrWhiteSpace(s) && fallbackKey != null) { s = CultureString(fallbackKey); }
        if (!string.IsNullOrWhiteSpace(s) && s != resxKey && s != fallbackKey) { meta.Content = s; }
      }
    }
    catch { /* SEO only: never break the page on it */ }
  }

  protected string ResourceFilePath
  {
    get
    {
      return _resPath ?? (_resPath = Localization.GetResourceFile(this, System.IO.Path.GetFileName(AppRelativeTemplateSourceDirectory + "2shine.resx" )));
    }
  }
  private string _resPath;
</script>

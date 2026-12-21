/**
 * Public site config for Knight Group forms.
 * Turnstile widget (invisible mode, www.knightgroup.com & knightgroup.com).
 * Public sitekey only — TURNSTILE_SECRET_KEY is bound exclusively as a Worker secret on kg-contact-turnstile.
 */
window.KG_FORMS = {
  turnstileSiteKey: '0x4AAAAAAG606h1-HwmO_S96'
};

/** Site-wide phone CTA — matches header `header-btn-primary kg-header-call` markup */
window.KG_PHONE = {
  tel: 'tel:+18136493341',
  display: '(813) 649-3341',
  title: 'Click to call or text (813) 649-3341',
  ariaLabel: 'Call or text (813) 649-3341'
};

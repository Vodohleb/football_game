/**
 * Nationality name -> ISO 3166-1 alpha-2 mapping used for flag rendering.
 * Mirrors the backend `app.modules.catalog.countries` mapping.
 */
export const NATIONALITY_CODES: Record<string, string> = {
  Albania: 'AL',
  Algeria: 'DZ',
  Angola: 'AO',
  Argentina: 'AR',
  Armenia: 'AM',
  Australia: 'AU',
  Austria: 'AT',
  Belgium: 'BE',
  'Bosnia and Herzegovina': 'BA',
  Brazil: 'BR',
  Bulgaria: 'BG',
  'Burkina Faso': 'BF',
  Burundi: 'BI',
  Cameroon: 'CM',
  Canada: 'CA',
  'Cape Verde Islands': 'CV',
  'Central African Republic': 'CF',
  Chile: 'CL',
  Colombia: 'CO',
  Comoros: 'KM',
  'Congo DR': 'CD',
  'Costa Rica': 'CR',
  Croatia: 'HR',
  'Czech Republic': 'CZ',
  "Côte d'Ivoire": 'CI',
  "Cote d'Ivoire": 'CI',
  Denmark: 'DK',
  'Dominican Republic': 'DO',
  Ecuador: 'EC',
  Egypt: 'EG',
  England: 'GB-ENG',
  'Equatorial Guinea': 'GQ',
  Finland: 'FI',
  France: 'FR',
  Gabon: 'GA',
  Gambia: 'GM',
  Georgia: 'GE',
  Germany: 'DE',
  Ghana: 'GH',
  Greece: 'GR',
  Guatemala: 'GT',
  Guinea: 'GN',
  'Guinea-Bissau': 'GW',
  Haiti: 'HT',
  Holland: 'NL',
  Honduras: 'HN',
  Hungary: 'HU',
  Iceland: 'IS',
  Indonesia: 'ID',
  Iran: 'IR',
  Israel: 'IL',
  Italy: 'IT',
  Jamaica: 'JM',
  Japan: 'JP',
  Jordan: 'JO',
  'Korea Republic': 'KR',
  Kosovo: 'XK',
  Liberia: 'LR',
  Libya: 'LY',
  Luxembourg: 'LU',
  Malawi: 'MW',
  Mali: 'ML',
  Mauritania: 'MR',
  Mexico: 'MX',
  Montenegro: 'ME',
  Morocco: 'MA',
  Mozambique: 'MZ',
  'New Caledonia': 'NC',
  'New Zealand': 'NZ',
  Nigeria: 'NG',
  'North Macedonia': 'MK',
  'Northern Ireland': 'GB-NIR',
  Norway: 'NO',
  Panama: 'PA',
  Paraguay: 'PY',
  Peru: 'PE',
  Philippines: 'PH',
  Poland: 'PL',
  Portugal: 'PT',
  'Republic of Ireland': 'IE',
  Romania: 'RO',
  Russia: 'RU',
  'Saudi Arabia': 'SA',
  Scotland: 'GB-SCT',
  Senegal: 'SN',
  Serbia: 'RS',
  Slovakia: 'SK',
  Slovenia: 'SI',
  'South Africa': 'ZA',
  Spain: 'ES',
  Suriname: 'SR',
  Sweden: 'SE',
  Switzerland: 'CH',
  Togo: 'TG',
  'Trinidad and Tobago': 'TT',
  Tunisia: 'TN',
  Turkey: 'TR',
  Ukraine: 'UA',
  'United Arab Emirates': 'AE',
  'United States': 'US',
  Uruguay: 'UY',
  Uzbekistan: 'UZ',
  Venezuela: 'VE',
  Wales: 'GB-WLS',
  Zambia: 'ZM',
  Zimbabwe: 'ZW',
};

export function nationalityToCode(name: string | null | undefined): string | null {
  if (!name) {
    return null;
  }
  return NATIONALITY_CODES[name.trim()] ?? null;
}

export function flagEmoji(code: string | null | undefined): string | null {
  if (!code) {
    return null;
  }
  const base = code.split('-')[0].toUpperCase();
  if (!/^[A-Z]{2}$/.test(base)) {
    return null;
  }
  return String.fromCodePoint(
    ...Array.from(base).map((character) => 0x1f1e6 + character.charCodeAt(0) - 65),
  );
}

export function countryCodeLabel(
  name: string | null | undefined,
  code: string | null | undefined,
): string {
  return (code ?? nationalityToCode(name) ?? name ?? '').toString();
}

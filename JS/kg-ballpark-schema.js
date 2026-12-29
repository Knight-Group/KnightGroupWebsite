/**
 * Knight Group Pinellas Instant Ballpark Estimator — Canonical JSON Schema (Draft-07) & Rate/ZIP Catalog.
 * Source of truth: 46 official Pinellas County residential ZIP codes, 14 residential handyman tasks,
 * public rate card ($150/$75 Standard, $200/$100 Specialty, $150/$200 Emergency), and
 * Florida F.S. § 489.103(9) (< $2,500) + Pinellas PCCLB licensed-trade scope guardrails.
 */
(function (root) {
  'use strict';

  var SERVICE_SCHEMA = {
  "$schema": "http://json-schema.org/draft-07/schema#",
  "$id": "https://www.knightgroup.com/schemas/pinellas-ballpark-estimator.v1.json",
  "title": "Knight Group Pinellas Instant Ballpark Estimator",
  "description": "Public residential handyman ballpark estimator for Pinellas County, FL. Knight Group Handyman Services LLC is experienced, registered, and insured. Non-binding ballpark range only; written estimate and approval required before scheduling.",
  "type": "object",
  "required": [
    "zipCode",
    "dispatchTier",
    "materialsPreference",
    "selectedTasks"
  ],
  "properties": {
    "zipCode": {
      "type": "string",
      "title": "Pinellas County ZIP Code",
      "description": "Enter your 5-digit Pinellas County ZIP code (46 inland and coastal ZIPs served from Safety Harbor).",
      "pattern": "^[0-9]{5}$",
      "minLength": 5,
      "maxLength": 5,
      "default": "34695"
    },
    "propertyType": {
      "type": "string",
      "title": "Property Type",
      "enum": [
        "single_family",
        "condo_townhome",
        "vacation_home"
      ],
      "enumNames": [
        "Single-Family Home",
        "Condo / Townhome (HOA)",
        "Seasonal / Snowbird Residence"
      ],
      "default": "single_family"
    },
    "dispatchTier": {
      "type": "string",
      "title": "Scheduling & Dispatch Tier",
      "enum": [
        "scheduled",
        "emergency_regular",
        "emergency_after_hours"
      ],
      "enumNames": [
        "Standard Scheduled Visit ($0 dispatch fee)",
        "Emergency Dispatch — Regular Hours Mon–Fri 8 AM–5 PM (+$150 fee)",
        "Emergency Dispatch — After-Hours, Weekend, or Holiday (+$200 fee)"
      ],
      "default": "scheduled"
    },
    "materialsPreference": {
      "type": "string",
      "title": "Materials Allowance",
      "enum": [
        "kg_supplied",
        "customer_supplied"
      ],
      "enumNames": [
        "Include Estimated Materials Allowance",
        "I Will Supply All Materials ($0 materials line)"
      ],
      "default": "kg_supplied"
    },
    "selectedTasks": {
      "type": "array",
      "title": "In-Scope Handyman Tasks",
      "minItems": 0,
      "items": {
        "type": "object",
        "required": [
          "taskId",
          "quantity"
        ],
        "properties": {
          "taskId": {
            "type": "string",
            "title": "Service Task",
            "enum": [
              "drywall_patch_texture",
              "interior_door_trim",
              "faucet_fixture_swap",
              "fan_light_swap",
              "tv_mount_shelving",
              "caulk_grout_refresh",
              "pressure_wash_deck",
              "furniture_closet_assembly",
              "punch_list_bundle",
              "screen_lanai_rescreen",
              "locks_weatherstrip_seal",
              "tile_floor_transition",
              "cabinet_hinge_drawer_carpentry",
              "minisplit_coil_cleaning"
            ],
            "enumNames": [
              "Drywall Patch & Texture Match",
              "Interior Door & Baseboard Trim Repair",
              "Faucet / Toilet Valve Swap (Casual Existing Connections)",
              "Ceiling Fan / Light Fixture Like-for-Like Swap",
              "TV Wall Mounting & Accent Shelving",
              "Tub, Shower & Window Caulking / Grout Refresh",
              "Pressure Washing & Minor Deck Board Repair",
              "Furniture & Modular Closet Assembly",
              "Half-Day Homeowner Punch-List Bundle",
              "Lanai / Patio Screen Rescreening & Door Rollers",
              "Deadbolt, Smart Lock & Hurricane Weatherstripping",
              "Specialty Tile Patch & LVP Floor Transition",
              "Specialty Cabinet Repair & Custom Trim Carpentry",
              "Specialty Mini-Split Coil Cleaning (Non-Refrigerant)"
            ]
          },
          "quantity": {
            "type": "integer",
            "title": "Quantity",
            "minimum": 1,
            "maximum": 25,
            "default": 1
          },
          "complexity": {
            "type": "string",
            "title": "Job Complexity",
            "enum": [
              "standard",
              "involved"
            ],
            "enumNames": [
              "Standard Access / Typical Condition",
              "Involved (High Ceiling, Concrete Block, or Heavy Prep)"
            ],
            "default": "standard"
          }
        }
      }
    },
    "licensedScopeFlags": {
      "type": "array",
      "title": "FL Statute & Pinellas PCCLB Licensed-Trade Scope Check",
      "description": "Select any item below if your project includes it. These scopes require a Florida state or Pinellas County (PCCLB) contractor license.",
      "uniqueItems": true,
      "items": {
        "type": "string",
        "enum": [
          "structural_framing",
          "electrical_panel_circuits",
          "permitted_plumbing_water_heater_sewer",
          "roofing_work",
          "hvac_refrigerant",
          "pcclb_fence_install"
        ],
        "enumNames": [
          "Structural framing, load-bearing walls, or beam/foundation work",
          "Main electrical panel, subpanel, new circuits, or permitted wiring",
          "Water heater replacement, main sewer/drain line, or permitted plumbing",
          "Roof replacement, structural roof repair, or shingle/tile/flat-roof work",
          "HVAC refrigerant work, condenser/air-handler replacement, or ductwork",
          "New fence installation or major fence replacement (Pinellas PCCLB Class 54)"
        ]
      },
      "default": []
    },
    "projectNotes": {
      "type": "string",
      "title": "Project Details for Written Estimate",
      "description": "Describe dimensions, photos you plan to share, or HOA access instructions.",
      "maxLength": 500,
      "default": ""
    }
  },
  "x-rjsf-uiSchema": {
    "zipCode": {
      "ui:placeholder": "e.g. 34695",
      "ui:options": {
        "inputType": "text"
      }
    },
    "dispatchTier": {
      "ui:widget": "radio"
    },
    "materialsPreference": {
      "ui:widget": "radio"
    },
    "licensedScopeFlags": {
      "ui:widget": "checkboxes"
    },
    "projectNotes": {
      "ui:widget": "textarea",
      "ui:options": {
        "rows": 3
      }
    }
  },
  "x-kg-config": {
    "brand": {
      "companyName": "Knight Group Handyman Services LLC",
      "shortName": "Knight Group",
      "positioning": "Experienced, Registered, and Insured",
      "homeBase": "Safety Harbor, FL 34695",
      "serviceCounty": "Pinellas County, FL",
      "publicPhone": "(813) 649-3341",
      "publicPhoneTel": "+18136493341",
      "websiteUrl": "https://www.knightgroup.com",
      "intakeUrl": "https://www.knightgroup.com/booking",
      "pricingUrl": "https://www.knightgroup.com/pricing"
    },
    "rateCard": {
      "standard": {
        "id": "standard",
        "label": "Standard Handyman Rate",
        "firstHourUsd": 150,
        "additionalHourUsd": 75,
        "minimumHours": 1,
        "summary": "$150 first hour / $75 each additional hour (no 2-hour minimum)"
      },
      "specialty": {
        "id": "specialty",
        "label": "Specialty Rate",
        "firstHourUsd": 200,
        "additionalHourUsd": 100,
        "minimumHours": 1,
        "summary": "$200 first hour / $100 each additional hour"
      },
      "emergencyDispatch": {
        "scheduled": {
          "id": "scheduled",
          "label": "Standard Scheduled Visit",
          "feeUsd": 0,
          "detail": "Normal scheduling queue after written estimate approval"
        },
        "emergency_regular": {
          "id": "emergency_regular",
          "label": "Emergency Dispatch (Regular Hours)",
          "feeUsd": 150,
          "detail": "Mon–Fri 8:00 AM–5:00 PM urgent dispatch fee"
        },
        "emergency_after_hours": {
          "id": "emergency_after_hours",
          "label": "Emergency Dispatch (After-Hours / Weekend / Holiday)",
          "feeUsd": 200,
          "detail": "Evenings, weekends, and holidays urgent dispatch fee"
        }
      },
      "complexityMultipliers": {
        "standard": 1,
        "involved": 1.25
      }
    },
    "compliance": {
      "floridaStatute": "F.S. § 489.103(9)",
      "localBoard": "Pinellas County Construction Licensing Board (PCCLB)",
      "statutoryAggregateCapUsd": 2500,
      "warningThresholdUsd": 2100,
      "nonBindingNotice": "Ballpark ranges are non-binding planning estimates only. No appointment, arrival window, or booking is scheduled until Knight Group reviews your project photos and details, sends a written estimate, and you review and approve it.",
      "positioningNotice": "Knight Group Handyman Services LLC is an experienced, registered, and insured Florida handyman business — not a licensed general, electrical, plumbing, HVAC, roofing, or fence contractor.",
      "statuteCapNotice": "Florida Statute § 489.103(9) restricts casual handyman work to projects with an aggregate contract price (labor, materials, and all other items combined) strictly under $2,500 and excludes work requiring a state or Pinellas County (PCCLB) contractor license or permit."
    },
    "tasks": [
      {
        "id": "drywall_patch_texture",
        "name": "Drywall Patch & Texture Match",
        "category": "Walls & Ceilings",
        "rateTier": "standard",
        "unitLabel": "patch",
        "description": "Cut, back, tape, mud, and blend knockdown or orange-peel drywall repairs ready for paint touch-up.",
        "hours": {
          "low": 1.0,
          "expected": 1.5,
          "high": 2.25
        },
        "materialsUsd": {
          "low": 20,
          "expected": 35,
          "high": 55
        },
        "scopeNote": "Non-structural drywall surface patching and texture blending."
      },
      {
        "id": "interior_door_trim",
        "name": "Interior Door & Baseboard Trim Repair",
        "category": "Doors & Carpentry",
        "rateTier": "standard",
        "unitLabel": "door / section",
        "description": "Plane sticking doors, align hinges, replace interior knobs/levers, or repair damaged baseboard and casing.",
        "hours": {
          "low": 1.0,
          "expected": 1.5,
          "high": 2.5
        },
        "materialsUsd": {
          "low": 15,
          "expected": 35,
          "high": 75
        },
        "scopeNote": "Interior non-structural trim, hardware, and pre-hung or slab adjustments."
      },
      {
        "id": "faucet_fixture_swap",
        "name": "Faucet / Toilet Valve Swap (Casual Existing Connections)",
        "category": "Kitchen & Bath",
        "rateTier": "standard",
        "unitLabel": "fixture",
        "description": "Casual like-for-like kitchen/bath faucet swap, braided supply line replacement, or toilet flapper/fill-valve refresh on working existing shutoffs.",
        "hours": {
          "low": 1.0,
          "expected": 1.5,
          "high": 2.0
        },
        "materialsUsd": {
          "low": 15,
          "expected": 35,
          "high": 65
        },
        "scopeNote": "Casual non-permitted scope on existing accessible shutoffs only. Pipe rerouting, water heaters, and sewer/drain lines require a FL/PCCLB licensed plumber."
      },
      {
        "id": "fan_light_swap",
        "name": "Ceiling Fan / Light Fixture Like-for-Like Swap",
        "category": "Fixtures & Mounting",
        "rateTier": "standard",
        "unitLabel": "fixture",
        "description": "Replace an existing ceiling fan or light fixture like-for-like onto an existing properly rated ceiling box and existing switch leg.",
        "hours": {
          "low": 1.0,
          "expected": 1.5,
          "high": 2.25
        },
        "materialsUsd": {
          "low": 10,
          "expected": 20,
          "high": 40
        },
        "scopeNote": "Existing UL-rated junction box and existing wiring only. New circuits, panel work, or box rewiring require a FL/PCCLB licensed electrician."
      },
      {
        "id": "tv_mount_shelving",
        "name": "TV Wall Mounting & Accent Shelving",
        "category": "Fixtures & Mounting",
        "rateTier": "standard",
        "unitLabel": "mount / wall",
        "description": "Stud or Pinellas concrete-block TV mounting, soundbar bracket install, floating shelves, and surface cord cover installation.",
        "hours": {
          "low": 1.0,
          "expected": 1.5,
          "high": 2.0
        },
        "materialsUsd": {
          "low": 20,
          "expected": 45,
          "high": 80
        },
        "scopeNote": "Mechanical mounting and surface cord concealment only (no in-wall electrical wiring)."
      },
      {
        "id": "caulk_grout_refresh",
        "name": "Tub, Shower & Window Caulking / Grout Refresh",
        "category": "Kitchen & Bath",
        "rateTier": "standard",
        "unitLabel": "bath / zone",
        "description": "Strip failing mold-prone caulk, clean seams, and apply Florida humidity-rated silicone around tubs, showers, counters, or exterior window perimeters.",
        "hours": {
          "low": 1.25,
          "expected": 1.75,
          "high": 2.5
        },
        "materialsUsd": {
          "low": 20,
          "expected": 35,
          "high": 60
        },
        "scopeNote": "Preventative sealing and minor grout spot-repair."
      },
      {
        "id": "pressure_wash_deck",
        "name": "Pressure Washing & Minor Deck Board Repair",
        "category": "Exterior & Coastal",
        "rateTier": "standard",
        "unitLabel": "area / section",
        "description": "Driveway, lanai, or walkway pressure washing plus replacing loose deck boards or securing deck railings with exterior stainless screws.",
        "hours": {
          "low": 1.5,
          "expected": 2.5,
          "high": 3.5
        },
        "materialsUsd": {
          "low": 15,
          "expected": 45,
          "high": 95
        },
        "scopeNote": "Surface wash and minor non-structural board/fastener repair only; structural framing or ledger rebuilds require a licensed contractor."
      },
      {
        "id": "furniture_closet_assembly",
        "name": "Furniture & Modular Closet Assembly",
        "category": "Home Organization",
        "rateTier": "standard",
        "unitLabel": "unit",
        "description": "Assemble flat-pack furniture, garage storage racks, or modular closet organizers and anchor tip-prone units safely to wall studs.",
        "hours": {
          "low": 1.0,
          "expected": 1.75,
          "high": 2.75
        },
        "materialsUsd": {
          "low": 5,
          "expected": 15,
          "high": 30
        },
        "scopeNote": "Customer provides boxed furniture/closet kit; allowance covers heavy-duty wall anchors and fasteners."
      },
      {
        "id": "punch_list_bundle",
        "name": "Half-Day Homeowner Punch-List Bundle",
        "category": "Multi-Task Bundles",
        "rateTier": "standard",
        "unitLabel": "half-day block",
        "description": "Knock out multiple small around-the-house fixes in one visit (loose hardware, squeaky hinges, towel bars, blinds, minor caulk, picture hanging).",
        "hours": {
          "low": 3.0,
          "expected": 4.0,
          "high": 5.0
        },
        "materialsUsd": {
          "low": 35,
          "expected": 65,
          "high": 110
        },
        "scopeNote": "Covers general non-permitted residential repairs under F.S. § 489.103(9)."
      },
      {
        "id": "screen_lanai_rescreen",
        "name": "Lanai / Patio Screen Rescreening & Door Rollers",
        "category": "Exterior & Coastal",
        "rateTier": "standard",
        "unitLabel": "2 panels / door",
        "description": "Re-spline torn fiberglass or pet-resistant lanai screen panels and replace rusted screen door rollers, latches, or closers.",
        "hours": {
          "low": 1.0,
          "expected": 1.5,
          "high": 2.25
        },
        "materialsUsd": {
          "low": 25,
          "expected": 45,
          "high": 75
        },
        "scopeNote": "Screen mesh and door hardware replacement only; structural aluminum cage erection requires a licensed contractor."
      },
      {
        "id": "locks_weatherstrip_seal",
        "name": "Deadbolt, Smart Lock & Hurricane Weatherstripping",
        "category": "Doors & Carpentry",
        "rateTier": "standard",
        "unitLabel": "door",
        "description": "Swap exterior deadbolts or keypad smart locks, install door sweeps, and refresh perimeter weatherstripping to keep Florida heat and rain out.",
        "hours": {
          "low": 0.75,
          "expected": 1.25,
          "high": 1.75
        },
        "materialsUsd": {
          "low": 20,
          "expected": 40,
          "high": 75
        },
        "scopeNote": "Hardware swap and perimeter sealing on existing door frames."
      },
      {
        "id": "tile_floor_transition",
        "name": "Specialty Tile Patch & LVP Floor Transition",
        "category": "Specialty Finishes",
        "rateTier": "specialty",
        "unitLabel": "area",
        "description": "Replace cracked ceramic/porcelain floor tiles, repair damaged luxury vinyl planks, and install flush T-molding or reducer transitions.",
        "hours": {
          "low": 1.5,
          "expected": 2.25,
          "high": 3.25
        },
        "materialsUsd": {
          "low": 35,
          "expected": 70,
          "high": 120
        },
        "scopeNote": "Specialty finish rate ($200 1st hr / $100 add'l hr). Customer supplies matching replacement tile/plank if discontinued."
      },
      {
        "id": "cabinet_hinge_drawer_carpentry",
        "name": "Specialty Cabinet Repair & Custom Trim Carpentry",
        "category": "Specialty Finishes",
        "rateTier": "specialty",
        "unitLabel": "section",
        "description": "Rebuild blown-out cabinet hinge cups, replace soft-close drawer slides, repair under-sink cabinet floors, or fit custom wainscot/crown trim.",
        "hours": {
          "low": 1.5,
          "expected": 2.5,
          "high": 3.5
        },
        "materialsUsd": {
          "low": 30,
          "expected": 65,
          "high": 120
        },
        "scopeNote": "Specialty finish carpentry rate ($200 1st hr / $100 add'l hr)."
      },
      {
        "id": "minisplit_coil_cleaning",
        "name": "Specialty Mini-Split Coil Cleaning (Non-Refrigerant)",
        "category": "Specialty Maintenance",
        "rateTier": "specialty",
        "unitLabel": "indoor head",
        "description": "Protective bib wash of ductless mini-split indoor evaporator coil, blower wheel, filters, and condensate drain line flush.",
        "hours": {
          "low": 1.25,
          "expected": 1.75,
          "high": 2.5
        },
        "materialsUsd": {
          "low": 20,
          "expected": 35,
          "high": 55
        },
        "scopeNote": "Non-refrigerant mechanical cleaning only ($200 1st hr / $100 add'l hr). Refrigerant handling or HVAC repair requires a licensed FL HVAC contractor."
      }
    ],
    "licensedTriggers": [
      {
        "id": "structural_framing",
        "label": "Structural Framing, Load-Bearing Walls, or Beam/Foundation Work",
        "statute": "Florida F.S. § 489.105(3)(a)–(c)",
        "requiredLicense": "FL Licensed General, Building, or Residential Contractor (CGC / CBC / CRC)",
        "reason": "Structural framing, load-bearing alterations, and foundation work require permits and a Florida-licensed structural contractor."
      },
      {
        "id": "electrical_panel_circuits",
        "label": "Main Electrical Panel, Subpanel, New Circuits, or Permitted Wiring",
        "statute": "Florida F.S. § 489.505 & Pinellas County PCCLB Electrical",
        "requiredLicense": "FL Licensed Electrical Contractor (EC / ER) or PCCLB Registered Electrical Contractor",
        "reason": "Panel work, new circuits, breakers, and permitted wiring cannot be performed under a handyman exemption in Pinellas County."
      },
      {
        "id": "permitted_plumbing_water_heater_sewer",
        "label": "Water Heater Install/Swap, Main Sewer/Drain Line, or Permitted Plumbing",
        "statute": "Florida F.S. § 489.105(3)(m) & Pinellas County PCCLB Plumbing",
        "requiredLicense": "FL Licensed Plumbing Contractor (CFC / RF) or PCCLB Plumbing Contractor",
        "reason": "Water heaters, main supply/sewer piping, and permitted plumbing modifications require a licensed plumbing contractor."
      },
      {
        "id": "roofing_work",
        "label": "Roof Replacement, Structural Roof Repair, or Shingle/Tile/Flat-Roof Membrane",
        "statute": "Florida F.S. § 489.105(3)(e)",
        "requiredLicense": "FL Licensed Roofing Contractor (CCC)",
        "reason": "Roofing repairs, flashing/membrane work, and roof replacements require a Florida state-certified roofing contractor."
      },
      {
        "id": "hvac_refrigerant",
        "label": "HVAC Refrigerant Work, Condenser/Air-Handler Replacement, or Ductwork",
        "statute": "Florida F.S. § 489.105(3)(f)–(g) & EPA Section 608",
        "requiredLicense": "FL Licensed Air-Conditioning / Mechanical Contractor (CAC / CMC)",
        "reason": "Any work involving HVAC refrigerant lines, compressors, air handlers, or duct alterations requires a licensed HVAC contractor."
      },
      {
        "id": "pcclb_fence_install",
        "label": "New Fence Installation or Major Fence Replacement (Pinellas PCCLB Class 54)",
        "statute": "Pinellas County PCCLB Chapter 22 — Class 54 Fence Erection",
        "requiredLicense": "Pinellas County PCCLB Licensed Class 54 Fence Erection Contractor",
        "reason": "Pinellas County strictly regulates fence erection under PCCLB Class 54; new fence installations require a PCCLB-licensed fence contractor."
      }
    ],
    "pinellasZips": [
      { "zip": "33701", "city": "St. Petersburg", "zone": "inland", "areaLabel": "Downtown St. Petersburg" },
      { "zip": "33702", "city": "St. Petersburg", "zone": "inland", "areaLabel": "North St. Petersburg / Meadowlawn" },
      { "zip": "33703", "city": "St. Petersburg", "zone": "coastal", "areaLabel": "Shore Acres / Northeast St. Petersburg" },
      { "zip": "33704", "city": "St. Petersburg", "zone": "coastal", "areaLabel": "Old Northeast / Snell Isle" },
      { "zip": "33705", "city": "St. Petersburg", "zone": "coastal", "areaLabel": "Old Southeast / Coquina Key" },
      { "zip": "33706", "city": "St. Pete Beach", "zone": "coastal", "areaLabel": "St. Pete Beach / Treasure Island / Pass-a-Grille" },
      { "zip": "33707", "city": "Gulfport", "zone": "coastal", "areaLabel": "Gulfport / South Pasadena" },
      { "zip": "33708", "city": "Madeira Beach", "zone": "coastal", "areaLabel": "Madeira Beach / Redington Beach / Redington Shores" },
      { "zip": "33709", "city": "Kenneth City", "zone": "inland", "areaLabel": "Kenneth City / West St. Petersburg" },
      { "zip": "33710", "city": "St. Petersburg", "zone": "inland", "areaLabel": "Tyrone / Jungle Terrace" },
      { "zip": "33711", "city": "St. Petersburg", "zone": "coastal", "areaLabel": "Gulfport / Clam Bayou / Marina District" },
      { "zip": "33712", "city": "St. Petersburg", "zone": "coastal", "areaLabel": "Pinellas Point / Maximo" },
      { "zip": "33713", "city": "St. Petersburg", "zone": "inland", "areaLabel": "Historic Kenwood / Disston Heights" },
      { "zip": "33714", "city": "St. Petersburg", "zone": "inland", "areaLabel": "Lealman / North Central St. Petersburg" },
      { "zip": "33715", "city": "Tierra Verde", "zone": "coastal", "areaLabel": "Tierra Verde / Isla del Sol" },
      { "zip": "33716", "city": "St. Petersburg", "zone": "inland", "areaLabel": "Gateway / Carillon" },
      { "zip": "33755", "city": "Clearwater", "zone": "inland", "areaLabel": "Downtown Clearwater / North Greenwood" },
      { "zip": "33756", "city": "Clearwater", "zone": "inland", "areaLabel": "South Clearwater / Belleair" },
      { "zip": "33759", "city": "Clearwater", "zone": "inland", "areaLabel": "East Clearwater / Del Oro" },
      { "zip": "33760", "city": "Clearwater", "zone": "inland", "areaLabel": "Highpoint / Clearwater South" },
      { "zip": "33761", "city": "Clearwater", "zone": "inland", "areaLabel": "Countryside / North Clearwater" },
      { "zip": "33762", "city": "Clearwater", "zone": "inland", "areaLabel": "Feather Sound / Clearwater Gateway" },
      { "zip": "33763", "city": "Clearwater", "zone": "inland", "areaLabel": "North Clearwater / Dunedin Border" },
      { "zip": "33764", "city": "Clearwater", "zone": "inland", "areaLabel": "Morningside / Clearwater Central" },
      { "zip": "33765", "city": "Clearwater", "zone": "inland", "areaLabel": "Central Clearwater" },
      { "zip": "33767", "city": "Clearwater Beach", "zone": "coastal", "areaLabel": "Clearwater Beach / Sand Key / Island Estates" },
      { "zip": "33770", "city": "Largo", "zone": "inland", "areaLabel": "West Largo / Belleair Bluffs" },
      { "zip": "33771", "city": "Largo", "zone": "inland", "areaLabel": "East Largo" },
      { "zip": "33772", "city": "Seminole", "zone": "coastal", "areaLabel": "South Seminole / Bay Pines" },
      { "zip": "33773", "city": "Largo", "zone": "inland", "areaLabel": "South Largo / Ridgecrest" },
      { "zip": "33774", "city": "Largo", "zone": "inland", "areaLabel": "Southwest Largo / Indian Rocks Corridor" },
      { "zip": "33776", "city": "Seminole", "zone": "coastal", "areaLabel": "West Seminole / Oakhurst" },
      { "zip": "33777", "city": "Seminole", "zone": "inland", "areaLabel": "East Seminole / Bardmoor" },
      { "zip": "33778", "city": "Largo", "zone": "inland", "areaLabel": "Central Largo / North Seminole" },
      { "zip": "33781", "city": "Pinellas Park", "zone": "inland", "areaLabel": "South Pinellas Park" },
      { "zip": "33782", "city": "Pinellas Park", "zone": "inland", "areaLabel": "North Pinellas Park" },
      { "zip": "33785", "city": "Indian Rocks Beach", "zone": "coastal", "areaLabel": "Indian Rocks Beach / Indian Shores" },
      { "zip": "33786", "city": "Belleair Beach", "zone": "coastal", "areaLabel": "Belleair Beach / Belleair Shore" },
      { "zip": "34677", "city": "Oldsmar", "zone": "inland", "areaLabel": "Oldsmar / East Lake Corridor" },
      { "zip": "34683", "city": "Palm Harbor", "zone": "coastal", "areaLabel": "West Palm Harbor / Crystal Beach / Ozona" },
      { "zip": "34684", "city": "Palm Harbor", "zone": "inland", "areaLabel": "Central Palm Harbor" },
      { "zip": "34685", "city": "Palm Harbor", "zone": "inland", "areaLabel": "East Lake / Lansbrook / Palm Harbor" },
      { "zip": "34688", "city": "Tarpon Springs", "zone": "inland", "areaLabel": "East Lake / Tarpon Springs" },
      { "zip": "34689", "city": "Tarpon Springs", "zone": "coastal", "areaLabel": "Tarpon Springs / Sponge Docks / Sunset Beach" },
      { "zip": "34695", "city": "Safety Harbor", "zone": "inland", "areaLabel": "Safety Harbor — Knight Group Home Base" },
      { "zip": "34698", "city": "Dunedin", "zone": "coastal", "areaLabel": "Dunedin / Downtown & Coastal Causeway" }
    ]
  }
};

  if (typeof module !== 'undefined' && module.exports) {
    module.exports = SERVICE_SCHEMA;
  }
  if (root) {
    root.KG_BALLPARK_SCHEMA = SERVICE_SCHEMA;
  }
})(typeof globalThis !== 'undefined' ? globalThis : typeof window !== 'undefined' ? window : this);

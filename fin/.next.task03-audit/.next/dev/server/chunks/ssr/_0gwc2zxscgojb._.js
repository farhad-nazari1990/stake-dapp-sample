module.exports=[(()=>{"use strict";return["[project]/.next.task03-audit/src/app/not-found.tsx [app-rsc] (ecmascript)",((__turbopack_context__) => {


__turbopack_context__.s([
    "default",
    ()=>NotFound
]);
var __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$rsc$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$rsc$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/node_modules/next/dist/server/route-modules/app-page/vendored/rsc/react-jsx-dev-runtime.js [app-rsc] (ecmascript)");
var __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$dist$2f$client$2f$app$2d$dir$2f$link$2e$react$2d$server$2e$js__$5b$app$2d$rsc$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/node_modules/next/dist/client/app-dir/link.react-server.js [app-rsc] (ecmascript)");
var __TURBOPACK__imported__module__$5b$project$5d2f2e$next$2e$task03$2d$audit$2f$src$2f$content$2f$routes$2e$ts__$5b$app$2d$rsc$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/.next.task03-audit/src/content/routes.ts [app-rsc] (ecmascript)");
;
;
;
function NotFound() {
    return /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$rsc$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$rsc$5d$__$28$ecmascript$29$__["jsxDEV"])("main", {
        className: "site-container page-outline",
        children: [
            /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$rsc$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$rsc$5d$__$28$ecmascript$29$__["jsxDEV"])("h1", {
                children: "Page not found"
            }, void 0, false, {
                fileName: "[project]/.next.task03-audit/src/app/not-found.tsx",
                lineNumber: 7,
                columnNumber: 7
            }, this),
            /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$rsc$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$rsc$5d$__$28$ecmascript$29$__["jsxDEV"])("p", {
                children: "This address does not match a Forest Ledger page."
            }, void 0, false, {
                fileName: "[project]/.next.task03-audit/src/app/not-found.tsx",
                lineNumber: 8,
                columnNumber: 7
            }, this),
            /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$rsc$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$rsc$5d$__$28$ecmascript$29$__["jsxDEV"])(__TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$dist$2f$client$2f$app$2d$dir$2f$link$2e$react$2d$server$2e$js__$5b$app$2d$rsc$5d$__$28$ecmascript$29$__["default"], {
                href: __TURBOPACK__imported__module__$5b$project$5d2f2e$next$2e$task03$2d$audit$2f$src$2f$content$2f$routes$2e$ts__$5b$app$2d$rsc$5d$__$28$ecmascript$29$__["destinations"].home.path,
                children: __TURBOPACK__imported__module__$5b$project$5d2f2e$next$2e$task03$2d$audit$2f$src$2f$content$2f$routes$2e$ts__$5b$app$2d$rsc$5d$__$28$ecmascript$29$__["destinations"].home.label
            }, void 0, false, {
                fileName: "[project]/.next.task03-audit/src/app/not-found.tsx",
                lineNumber: 9,
                columnNumber: 7
            }, this)
        ]
    }, void 0, true, {
        fileName: "[project]/.next.task03-audit/src/app/not-found.tsx",
        lineNumber: 6,
        columnNumber: 5
    }, this);
}
}),"[project]/.next.task03-audit/src/content/routes.ts [app-rsc] (ecmascript)",((__turbopack_context__) => {


__turbopack_context__.s([
    "destinations",
    ()=>destinations,
    "modes",
    ()=>modes,
    "ranges",
    ()=>ranges,
    "routes",
    ()=>routes
]);
const modes = [
    "deposit",
    "withdraw"
];
const ranges = [
    "1M",
    "3M",
    "6M",
    "1Y"
];
const destinations = {
    home: {
        path: "/",
        label: "Return home"
    },
    demo: {
        path: "/app",
        label: "Open demo"
    },
    deposit: {
        path: "/app/earn",
        query: "mode=deposit",
        label: "Try a deposit"
    },
    withdraw: {
        path: "/app/earn",
        query: "mode=withdraw",
        label: "Withdraw"
    },
    activity: {
        path: "/app/portfolio",
        anchor: "activity",
        label: "View activity"
    },
    docs: {
        path: "/docs",
        label: "Read documentation"
    },
    settings: {
        path: "/app/settings",
        label: "Simulation settings"
    }
};
const routes = [
    {
        slug: "home",
        published: true,
        path: "/",
        title: "See where your stake goes.",
        intro: "Follow a simulated deposit from your available balance to your activity history.",
        primary: destinations.demo,
        evidence: [
            "simulation-scope"
        ],
        sections: [
            {
                id: "introduction",
                heading: "A position explained",
                text: "Available units, staked units and rewards represent different parts of a demo position.",
                links: [
                    {
                        path: "/products",
                        label: "How deposits work"
                    }
                ]
            },
            {
                id: "performance",
                heading: "Compare illustrative scenarios",
                text: "An illustrative index is separate from your demo balance.",
                links: [
                    {
                        path: "/explore",
                        label: "Explore scenarios"
                    }
                ]
            },
            {
                id: "provenance",
                heading: "Where the data comes from",
                text: "The FIN scenario uses fictional units, not live market data."
            },
            {
                id: "walkthrough",
                heading: "Deposit, review, receipt",
                text: "Review a proposed balance change before confirming. A receipt records the outcome."
            },
            {
                id: "showcase",
                heading: "Explore the workspace",
                text: "Start with a position, an action or its activity history.",
                links: [
                    {
                        path: "/app/portfolio",
                        label: "Portfolio"
                    },
                    {
                        path: "/app/earn",
                        label: "Earn"
                    },
                    destinations.activity
                ]
            },
            {
                id: "trust",
                heading: "What a simulation can show",
                text: "The demo describes how actions change fictional balances, not how investments perform."
            },
            {
                id: "faq",
                heading: "Frequently asked questions",
                text: "What to know before opening the demo."
            }
        ]
    },
    {
        slug: "products",
        published: true,
        path: "/products",
        title: "How deposits work",
        intro: "Trace a simulated deposit from entry to receipt.",
        primary: destinations.deposit,
        sections: [
            {
                id: "deposit",
                heading: "Deposit",
                text: "Choose an amount from the available balance in DEMO units."
            },
            {
                id: "review",
                heading: "Review",
                text: "Compare the current and resulting balances before confirming."
            },
            {
                id: "receipt",
                heading: "Receipt",
                text: "A confirmed attempt moves units from available to staked and records the result."
            },
            {
                id: "limits",
                heading: "Withdrawal limits",
                text: "A withdrawal cannot exceed the staked balance. Neither action transfers real assets.",
                links: [
                    {
                        path: "/",
                        anchor: "faq",
                        label: "Read the demo FAQ"
                    }
                ]
            }
        ]
    },
    {
        slug: "explore",
        published: true,
        path: "/explore",
        title: "Compare scenarios",
        intro: "Understand how fictional history will be compared.",
        primary: {
            path: "/app/explore",
            label: "Inspect scenario"
        },
        sections: [
            {
                id: "comparison",
                heading: "Common basis",
                text: "Compare observations on the same UTC dates, starting at the first common valid observation."
            },
            {
                id: "assumptions",
                heading: "Source and assumptions",
                text: "This outline has no comparison series yet. The planned index is illustrative, not a return forecast.",
                links: [
                    {
                        path: "/docs",
                        anchor: "data",
                        label: "Read the data definitions"
                    }
                ]
            }
        ]
    },
    {
        slug: "about",
        published: true,
        path: "/about",
        title: "About the project",
        intro: "A frontend prototype for understanding staking mechanics.",
        primary: destinations.docs,
        evidence: [
            "simulation-scope"
        ],
        sections: [
            {
                id: "scope",
                heading: "What is simulated",
                text: "The interface describes fictional deposits, withdrawals and their outcomes."
            },
            {
                id: "evidence",
                heading: "Evidence policy",
                text: "Fictional examples are labeled; unsupported performance and third-party claims are omitted.",
                links: [
                    {
                        path: "/docs",
                        anchor: "limitations",
                        label: "Read the limitations"
                    }
                ]
            }
        ]
    },
    {
        slug: "docs",
        published: true,
        path: "/docs",
        title: "Simulation mechanics",
        intro: "Definitions and rules for the demo as specified.",
        primary: destinations.demo,
        sections: [
            {
                id: "glossary",
                heading: "Glossary",
                text: "DEMO is the unit of the simulation. Available units can be deposited; staked units can be withdrawn."
            },
            {
                id: "data",
                heading: "Data definitions",
                text: "Balances and rewards are separate from the illustrative historical index."
            },
            {
                id: "rounding",
                heading: "Amount precision",
                text: "Amounts use four decimal places. Inputs with excess precision should be corrected rather than silently rounded."
            },
            {
                id: "examples",
                heading: "Example",
                text: "Fictional example: a 10.2500 DEMO deposit moves that amount from available to staked and leaves rewards unchanged."
            },
            {
                id: "failures",
                heading: "Failure states",
                text: "Rejected and failed attempts do not move units. To retry, first resolve any connection or balance issue."
            },
            {
                id: "reset",
                heading: "Reload and reset",
                text: "The planned simulation restarts its seed scenario on reload. Reset will allow you to restart without leaving the workspace."
            },
            {
                id: "limitations",
                heading: "Limitations",
                text: "The current pages are outlines. No real wallet, trading, signing or transfers are available."
            }
        ]
    },
    {
        slug: "privacy",
        published: true,
        path: "/privacy",
        title: "Browser state",
        intro: "What the current prototype stores and links to.",
        primary: destinations.home,
        evidence: [
            "browser-state"
        ],
        sections: [
            {
                id: "state",
                heading: "Browser state and links",
                text: "The current route outlines do not store account data or link to external services. Mode and range are URL selections."
            },
            {
                id: "hosting",
                heading: "Hosting practices",
                text: "Hosting practices are not documented here and still need review."
            }
        ]
    },
    {
        slug: "overview",
        published: true,
        path: "/app",
        title: "Overview",
        intro: "Understand what a demo position contains.",
        primary: {
            ...destinations.deposit,
            label: "Simulate deposit"
        },
        sections: [
            {
                id: "holdings",
                heading: "Holdings",
                text: "Available, staked and rewards balances are not yet active.",
                links: [
                    {
                        path: "/app/portfolio",
                        label: "Inspect positions"
                    }
                ]
            },
            {
                id: "history",
                heading: "History and recent activity",
                text: "No activity records or chart are available in this outline.",
                links: [
                    destinations.activity
                ]
            }
        ]
    },
    {
        slug: "portfolio",
        published: true,
        path: "/app/portfolio",
        title: "Portfolio",
        intro: "Inspect positions and the history of simulated actions.",
        primary: destinations.withdraw,
        sections: [
            {
                id: "positions",
                heading: "Positions",
                text: "Position balances and charts are not yet available.",
                links: [
                    destinations.deposit
                ]
            },
            {
                id: "activity",
                heading: "Activity",
                text: "No receipts are available in this outline."
            }
        ]
    },
    {
        slug: "earn",
        published: true,
        path: "/app/earn",
        title: "Earn",
        intro: "Choose how units will move between available and staked balances.",
        primary: destinations.docs,
        sections: [
            {
                id: "summary",
                heading: "Decision summary",
                text: "The planned quote shows the DEMO amount, simulated fee and resulting balances."
            },
            {
                id: "review",
                heading: "Review and confirmation",
                text: "Amount entry and confirmation are not implemented yet. No submission can move units."
            }
        ]
    },
    {
        slug: "analysis",
        published: true,
        path: "/app/explore",
        title: "Scenario analysis",
        intro: "Select a comparison window for the illustrative index.",
        primary: {
            path: "/app/earn",
            label: "Try scenario"
        },
        sections: [
            {
                id: "comparison",
                heading: "Period comparison",
                text: "The chart and corresponding data table are not yet available."
            },
            {
                id: "method",
                heading: "Method and source",
                text: "The planned series uses synthetic daily observations with gaps preserved.",
                links: [
                    {
                        path: "/docs",
                        anchor: "data",
                        label: "Data definitions"
                    }
                ]
            }
        ]
    },
    {
        slug: "settings",
        published: true,
        path: "/app/settings",
        title: "Simulation settings",
        intro: "Review the states that future simulation controls will reproduce.",
        primary: {
            path: "/app",
            label: "Return to overview"
        },
        sections: [
            {
                id: "scenario",
                heading: "Outcome and availability",
                text: "Outcome, demo connection and data availability controls are not yet enabled."
            },
            {
                id: "reset",
                heading: "Reset",
                text: "When the demo supports balance changes, reset will restore the original scenario after confirmation.",
                links: [
                    {
                        path: "/docs",
                        anchor: "reset",
                        label: "Read about reset"
                    }
                ]
            }
        ]
    }
];
}),"[project]/node_modules/@swc/helpers/cjs/_interop_require_wildcard.cjs [app-rsc] (ecmascript)",((__turbopack_context__, module, exports) => {


function _getRequireWildcardCache(nodeInterop) {
    if (typeof WeakMap !== "function") return null;
    var cacheBabelInterop = new WeakMap();
    var cacheNodeInterop = new WeakMap();
    return (_getRequireWildcardCache = function(nodeInterop) {
        return nodeInterop ? cacheNodeInterop : cacheBabelInterop;
    })(nodeInterop);
}
function _interop_require_wildcard(obj, nodeInterop) {
    if (!nodeInterop && obj && obj.__esModule) return obj;
    if (obj === null || typeof obj !== "object" && typeof obj !== "function") return {
        default: obj
    };
    var cache = _getRequireWildcardCache(nodeInterop);
    if (cache && cache.has(obj)) return cache.get(obj);
    var newObj = {
        __proto__: null
    };
    var hasPropertyDescriptor = Object.defineProperty && Object.getOwnPropertyDescriptor;
    for(var key in obj){
        if (key !== "default" && Object.prototype.hasOwnProperty.call(obj, key)) {
            var desc = hasPropertyDescriptor ? Object.getOwnPropertyDescriptor(obj, key) : null;
            if (desc && (desc.get || desc.set)) Object.defineProperty(newObj, key, desc);
            else newObj[key] = obj[key];
        }
    }
    newObj.default = obj;
    if (cache) cache.set(obj, newObj);
    return newObj;
}
exports._ = _interop_require_wildcard;
}),"[project]/node_modules/next/dist/client/app-dir/link.js [app-rsc] (ecmascript)",((__turbopack_context__) => {


var __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$dist$2f$client$2f$app$2d$dir$2f$link$2e$js__$5b$app$2d$rsc$5d$__$28$client__reference__proxy$29$__ = __turbopack_context__.i("[project]/node_modules/next/dist/client/app-dir/link.js [app-rsc] (client reference proxy)");
;
__turbopack_context__.n(__TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$dist$2f$client$2f$app$2d$dir$2f$link$2e$js__$5b$app$2d$rsc$5d$__$28$client__reference__proxy$29$__);
}),"[project]/node_modules/next/dist/client/app-dir/link.react-server.js [app-rsc] (ecmascript)",((__turbopack_context__, module, exports) => {


Object.defineProperty(exports, "__esModule", {
    value: true
});
0 && (module.exports = {
    default: null,
    useLinkStatus: null
});
function _export(target, all) {
    for(var name in all)Object.defineProperty(target, name, {
        enumerable: true,
        get: all[name]
    });
}
_export(exports, {
    default: function() {
        return LinkComponent;
    },
    useLinkStatus: function() {
        return _link.useLinkStatus;
    }
});
const _interop_require_wildcard = __turbopack_context__.r("[project]/node_modules/@swc/helpers/cjs/_interop_require_wildcard.cjs [app-rsc] (ecmascript)");
const _jsxruntime = __turbopack_context__.r("[project]/node_modules/next/dist/server/route-modules/app-page/vendored/rsc/react-jsx-runtime.js [app-rsc] (ecmascript)");
const _link = /*#__PURE__*/ _interop_require_wildcard._(__turbopack_context__.r("[project]/node_modules/next/dist/client/app-dir/link.js [app-rsc] (ecmascript)"));
function LinkComponent(props) {
    const isLegacyBehavior = props.legacyBehavior;
    const childIsHostComponent = typeof props.children === 'string' || typeof props.children === 'number' || // TODO(as-any): pre-existing cast, not yet reviewed
    // eslint-disable-next-line @next/internal/no-as-any
    typeof props.children?.type === 'string';
    const childIsClientComponent = // eslint-disable-next-line @next/internal/no-as-any
    props.children?.type?.$$typeof === Symbol.for('react.client.reference');
    if (isLegacyBehavior && !childIsHostComponent && !childIsClientComponent) {
        // TODO(as-any): pre-existing cast, not yet reviewed
        // eslint-disable-next-line @next/internal/no-as-any
        if (props.children?.type?.$$typeof === Symbol.for('react.lazy')) {
            console.error(`Using a Lazy Component as a direct child of \`<Link legacyBehavior>\` from a Server Component is not supported. If you need legacyBehavior, wrap your Lazy Component in a Client Component that renders the Link's \`<a>\` tag.`);
        } else {
            console.error(`Using a Server Component as a direct child of \`<Link legacyBehavior>\` is not supported. If you need legacyBehavior, wrap your Server Component in a Client Component that renders the Link's \`<a>\` tag.`);
        }
    }
    return /*#__PURE__*/ (0, _jsxruntime.jsx)(_link.default, {
        ...props
    });
}
if ((typeof exports.default === 'function' || typeof exports.default === 'object' && exports.default !== null) && typeof exports.default.__esModule === 'undefined') {
    Object.defineProperty(exports.default, '__esModule', {
        value: true
    });
    Object.assign(exports.default, exports);
    module.exports = exports.default;
}
})]})(),"[project]/.next.task03-audit/src/app/not-found.tsx [app-rsc] (ecmascript, Next.js Server Component)",(function(__turbopack_context__){

__turbopack_context__.n(__turbopack_context__.i("[project]/.next.task03-audit/src/app/not-found.tsx [app-rsc] (ecmascript)"));
}),"[project]/node_modules/next/dist/client/app-dir/link.js [app-rsc] (client reference proxy)",((__turbopack_context__, module, exports) => {

// This file is generated by next-core EcmascriptClientReferenceModule.
const { createClientModuleProxy } = __turbopack_context__.r("[project]/node_modules/next/dist/server/route-modules/app-page/vendored/rsc/react-server-dom-turbopack-server.js [app-rsc] (ecmascript)");
__turbopack_context__.n(createClientModuleProxy("[project]/node_modules/next/dist/client/app-dir/link.js"));
})];

//# sourceMappingURL=_0gwc2zxscgojb._.js.map
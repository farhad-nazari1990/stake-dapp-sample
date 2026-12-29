(()=>{"use strict";(globalThis.TURBOPACK||(globalThis.TURBOPACK=[])).push(["object"==typeof document?document.currentScript:void 0,"[project]/node_modules/next/dist/compiled/react/cjs/react-jsx-dev-runtime.development.js [app-client] (ecmascript)",((__turbopack_context__, module, exports) => {


/**
 * @license React
 * react-jsx-dev-runtime.development.js
 *
 * Copyright (c) Meta Platforms, Inc. and affiliates.
 *
 * This source code is licensed under the MIT license found in the
 * LICENSE file in the root directory of this source tree.
 */ "production" !== ("TURBOPACK compile-time value", "development") && function() {
    function getComponentNameFromType(type) {
        if (null == type) return null;
        if ("function" === typeof type) return type.$$typeof === REACT_CLIENT_REFERENCE ? null : type.displayName || type.name || null;
        if ("string" === typeof type) return type;
        switch(type){
            case REACT_FRAGMENT_TYPE:
                return "Fragment";
            case REACT_PROFILER_TYPE:
                return "Profiler";
            case REACT_STRICT_MODE_TYPE:
                return "StrictMode";
            case REACT_SUSPENSE_TYPE:
                return "Suspense";
            case REACT_SUSPENSE_LIST_TYPE:
                return "SuspenseList";
            case REACT_ACTIVITY_TYPE:
                return "Activity";
            case REACT_VIEW_TRANSITION_TYPE:
                return "ViewTransition";
        }
        if ("object" === typeof type) switch("number" === typeof type.tag && console.error("Received an unexpected object in getComponentNameFromType(). This is likely a bug in React. Please file an issue."), type.$$typeof){
            case REACT_PORTAL_TYPE:
                return "Portal";
            case REACT_CONTEXT_TYPE:
                return type.displayName || "Context";
            case REACT_CONSUMER_TYPE:
                return (type._context.displayName || "Context") + ".Consumer";
            case REACT_FORWARD_REF_TYPE:
                var innerType = type.render;
                type = type.displayName;
                type || (type = innerType.displayName || innerType.name || "", type = "" !== type ? "ForwardRef(" + type + ")" : "ForwardRef");
                return type;
            case REACT_MEMO_TYPE:
                return innerType = type.displayName || null, null !== innerType ? innerType : getComponentNameFromType(type.type) || "Memo";
            case REACT_LAZY_TYPE:
                innerType = type._payload;
                type = type._init;
                try {
                    return getComponentNameFromType(type(innerType));
                } catch (x) {}
        }
        return null;
    }
    function testStringCoercion(value) {
        return "" + value;
    }
    function checkKeyStringCoercion(value) {
        try {
            testStringCoercion(value);
            var JSCompiler_inline_result = !1;
        } catch (e) {
            JSCompiler_inline_result = !0;
        }
        if (JSCompiler_inline_result) {
            JSCompiler_inline_result = console;
            var JSCompiler_temp_const = JSCompiler_inline_result.error;
            var JSCompiler_inline_result$jscomp$0 = "function" === typeof Symbol && Symbol.toStringTag && value[Symbol.toStringTag] || value.constructor.name || "Object";
            JSCompiler_temp_const.call(JSCompiler_inline_result, "The provided key is an unsupported type %s. This value must be coerced to a string before using it here.", JSCompiler_inline_result$jscomp$0);
            return testStringCoercion(value);
        }
    }
    function getTaskName(type) {
        if (type === REACT_FRAGMENT_TYPE) return "<>";
        if ("object" === typeof type && null !== type && type.$$typeof === REACT_LAZY_TYPE) return "<...>";
        try {
            var name = getComponentNameFromType(type);
            return name ? "<" + name + ">" : "<...>";
        } catch (x) {
            return "<...>";
        }
    }
    function getOwner() {
        var dispatcher = ReactSharedInternals.A;
        return null === dispatcher ? null : dispatcher.getOwner();
    }
    function UnknownOwner() {
        return Error("react-stack-top-frame");
    }
    function hasValidKey(config) {
        if (hasOwnProperty.call(config, "key")) {
            var getter = Object.getOwnPropertyDescriptor(config, "key").get;
            if (getter && getter.isReactWarning) return !1;
        }
        return void 0 !== config.key;
    }
    function defineKeyPropWarningGetter(props, displayName) {
        function warnAboutAccessingKey() {
            specialPropKeyWarningShown || (specialPropKeyWarningShown = !0, console.error("%s: `key` is not a prop. Trying to access it will result in `undefined` being returned. If you need to access the same value within the child component, you should pass it as a different prop. (https://react.dev/link/special-props)", displayName));
        }
        warnAboutAccessingKey.isReactWarning = !0;
        Object.defineProperty(props, "key", {
            get: warnAboutAccessingKey,
            configurable: !0
        });
    }
    function elementRefGetterWithDeprecationWarning() {
        var componentName = getComponentNameFromType(this.type);
        didWarnAboutElementRef[componentName] || (didWarnAboutElementRef[componentName] = !0, console.error("Accessing element.ref was removed in React 19. ref is now a regular prop. It will be removed from the JSX Element type in a future release."));
        componentName = this.props.ref;
        return void 0 !== componentName ? componentName : null;
    }
    function ReactElement(type, key, props, owner, debugStack, debugTask) {
        var refProp = props.ref;
        type = {
            $$typeof: REACT_ELEMENT_TYPE,
            type: type,
            key: key,
            props: props,
            _owner: owner
        };
        null !== (void 0 !== refProp ? refProp : null) ? Object.defineProperty(type, "ref", {
            enumerable: !1,
            get: elementRefGetterWithDeprecationWarning
        }) : Object.defineProperty(type, "ref", {
            enumerable: !1,
            value: null
        });
        type._store = {};
        Object.defineProperty(type._store, "validated", {
            configurable: !1,
            enumerable: !1,
            writable: !0,
            value: 0
        });
        Object.defineProperty(type, "_debugInfo", {
            configurable: !1,
            enumerable: !1,
            writable: !0,
            value: null
        });
        Object.defineProperty(type, "_debugStack", {
            configurable: !1,
            enumerable: !1,
            writable: !0,
            value: debugStack
        });
        Object.defineProperty(type, "_debugTask", {
            configurable: !1,
            enumerable: !1,
            writable: !0,
            value: debugTask
        });
        Object.freeze && (Object.freeze(type.props), Object.freeze(type));
        return type;
    }
    function jsxDEVImpl(type, config, maybeKey, isStaticChildren, debugStack, debugTask) {
        var children = config.children;
        if (void 0 !== children) if (isStaticChildren) if (isArrayImpl(children)) {
            for(isStaticChildren = 0; isStaticChildren < children.length; isStaticChildren++)validateChildKeys(children[isStaticChildren]);
            Object.freeze && Object.freeze(children);
        } else console.error("React.jsx: Static children should always be an array. You are likely explicitly calling React.jsxs or React.jsxDEV. Use the Babel transform instead.");
        else validateChildKeys(children);
        if (hasOwnProperty.call(config, "key")) {
            children = getComponentNameFromType(type);
            var keys = Object.keys(config).filter(function(k) {
                return "key" !== k;
            });
            isStaticChildren = 0 < keys.length ? "{key: someKey, " + keys.join(": ..., ") + ": ...}" : "{key: someKey}";
            didWarnAboutKeySpread[children + isStaticChildren] || (keys = 0 < keys.length ? "{" + keys.join(": ..., ") + ": ...}" : "{}", console.error('A props object containing a "key" prop is being spread into JSX:\n  let props = %s;\n  <%s {...props} />\nReact keys must be passed directly to JSX without using spread:\n  let props = %s;\n  <%s key={someKey} {...props} />', isStaticChildren, children, keys, children), didWarnAboutKeySpread[children + isStaticChildren] = !0);
        }
        children = null;
        void 0 !== maybeKey && (checkKeyStringCoercion(maybeKey), children = "" + maybeKey);
        hasValidKey(config) && (checkKeyStringCoercion(config.key), children = "" + config.key);
        if ("key" in config) {
            maybeKey = {};
            for(var propName in config)"key" !== propName && (maybeKey[propName] = config[propName]);
        } else maybeKey = config;
        children && defineKeyPropWarningGetter(maybeKey, "function" === typeof type ? type.displayName || type.name || "Unknown" : type);
        return ReactElement(type, children, maybeKey, getOwner(), debugStack, debugTask);
    }
    function validateChildKeys(node) {
        isValidElement(node) ? node._store && (node._store.validated = 1) : "object" === typeof node && null !== node && node.$$typeof === REACT_LAZY_TYPE && ("fulfilled" === node._payload.status && isValidElement(node._payload.value) ? node._payload.value._store && (node._payload.value._store.validated = 1) : node._store && (node._store.validated = 1));
    }
    function isValidElement(object) {
        return "object" === typeof object && null !== object && object.$$typeof === REACT_ELEMENT_TYPE;
    }
    var React = __turbopack_context__.r("[project]/node_modules/next/dist/compiled/react/index.js [app-client] (ecmascript)"), REACT_ELEMENT_TYPE = Symbol.for("react.transitional.element"), REACT_PORTAL_TYPE = Symbol.for("react.portal"), REACT_FRAGMENT_TYPE = Symbol.for("react.fragment"), REACT_STRICT_MODE_TYPE = Symbol.for("react.strict_mode"), REACT_PROFILER_TYPE = Symbol.for("react.profiler"), REACT_CONSUMER_TYPE = Symbol.for("react.consumer"), REACT_CONTEXT_TYPE = Symbol.for("react.context"), REACT_FORWARD_REF_TYPE = Symbol.for("react.forward_ref"), REACT_SUSPENSE_TYPE = Symbol.for("react.suspense"), REACT_SUSPENSE_LIST_TYPE = Symbol.for("react.suspense_list"), REACT_MEMO_TYPE = Symbol.for("react.memo"), REACT_LAZY_TYPE = Symbol.for("react.lazy"), REACT_ACTIVITY_TYPE = Symbol.for("react.activity"), REACT_VIEW_TRANSITION_TYPE = Symbol.for("react.view_transition"), REACT_CLIENT_REFERENCE = Symbol.for("react.client.reference"), ReactSharedInternals = React.__CLIENT_INTERNALS_DO_NOT_USE_OR_WARN_USERS_THEY_CANNOT_UPGRADE, hasOwnProperty = Object.prototype.hasOwnProperty, isArrayImpl = Array.isArray, createTask = console.createTask ? console.createTask : function() {
        return null;
    };
    React = {
        react_stack_bottom_frame: function(callStackForError) {
            return callStackForError();
        }
    };
    var specialPropKeyWarningShown;
    var didWarnAboutElementRef = {};
    var unknownOwnerDebugStack = React.react_stack_bottom_frame.bind(React, UnknownOwner)();
    var unknownOwnerDebugTask = createTask(getTaskName(UnknownOwner));
    var didWarnAboutKeySpread = {};
    exports.Fragment = REACT_FRAGMENT_TYPE;
    exports.jsxDEV = function(type, config, maybeKey, isStaticChildren) {
        var trackActualOwner = 1e4 > ReactSharedInternals.recentlyCreatedOwnerStacks++;
        if (trackActualOwner) {
            var previousStackTraceLimit = Error.stackTraceLimit;
            Error.stackTraceLimit = 10;
            var debugStackDEV = Error("react-stack-top-frame");
            Error.stackTraceLimit = previousStackTraceLimit;
        } else debugStackDEV = unknownOwnerDebugStack;
        return jsxDEVImpl(type, config, maybeKey, isStaticChildren, debugStackDEV, trackActualOwner ? createTask(getTaskName(type)) : unknownOwnerDebugTask);
    };
}();
}),"[project]/node_modules/next/dist/compiled/react/jsx-dev-runtime.js [app-client] (ecmascript)",((__turbopack_context__, module, exports) => {


if ("TURBOPACK compile-time falsy", 0) //TURBOPACK unreachable
;
else {
    module.exports = __turbopack_context__.r("[project]/node_modules/next/dist/compiled/react/cjs/react-jsx-dev-runtime.development.js [app-client] (ecmascript)");
}
}),"[project]/src/app/(workspace)/app/error.tsx [app-client] (ecmascript)",((__turbopack_context__) => {


__turbopack_context__.s([
    "default",
    ()=>WorkspaceError
]);
var __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$dist$2f$compiled$2f$react$2f$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$client$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/node_modules/next/dist/compiled/react/jsx-dev-runtime.js [app-client] (ecmascript)");
var __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$dist$2f$client$2f$app$2d$dir$2f$link$2e$js__$5b$app$2d$client$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/node_modules/next/dist/client/app-dir/link.js [app-client] (ecmascript)");
var __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$content$2f$routes$2e$ts__$5b$app$2d$client$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/src/content/routes.ts [app-client] (ecmascript)");
"use client";
;
;
;
function WorkspaceError({ reset }) {
    return /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$dist$2f$compiled$2f$react$2f$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$client$5d$__$28$ecmascript$29$__["jsxDEV"])("section", {
        className: "page-outline",
        children: [
            /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$dist$2f$compiled$2f$react$2f$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$client$5d$__$28$ecmascript$29$__["jsxDEV"])("h1", {
                children: "The demo page could not load"
            }, void 0, false, {
                fileName: "[project]/src/app/(workspace)/app/error.tsx",
                lineNumber: 9,
                columnNumber: 7
            }, this),
            /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$dist$2f$compiled$2f$react$2f$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$client$5d$__$28$ecmascript$29$__["jsxDEV"])("p", {
                children: "Try again or leave the demo."
            }, void 0, false, {
                fileName: "[project]/src/app/(workspace)/app/error.tsx",
                lineNumber: 10,
                columnNumber: 7
            }, this),
            /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$dist$2f$compiled$2f$react$2f$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$client$5d$__$28$ecmascript$29$__["jsxDEV"])("button", {
                className: "primary-link",
                type: "button",
                onClick: reset,
                children: "Try again"
            }, void 0, false, {
                fileName: "[project]/src/app/(workspace)/app/error.tsx",
                lineNumber: 11,
                columnNumber: 7
            }, this),
            /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$dist$2f$compiled$2f$react$2f$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$client$5d$__$28$ecmascript$29$__["jsxDEV"])("p", {
                children: /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$dist$2f$compiled$2f$react$2f$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$client$5d$__$28$ecmascript$29$__["jsxDEV"])(__TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$dist$2f$client$2f$app$2d$dir$2f$link$2e$js__$5b$app$2d$client$5d$__$28$ecmascript$29$__["default"], {
                    href: __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$content$2f$routes$2e$ts__$5b$app$2d$client$5d$__$28$ecmascript$29$__["destinations"].home.path,
                    children: "Exit demo"
                }, void 0, false, {
                    fileName: "[project]/src/app/(workspace)/app/error.tsx",
                    lineNumber: 12,
                    columnNumber: 10
                }, this)
            }, void 0, false, {
                fileName: "[project]/src/app/(workspace)/app/error.tsx",
                lineNumber: 12,
                columnNumber: 7
            }, this)
        ]
    }, void 0, true, {
        fileName: "[project]/src/app/(workspace)/app/error.tsx",
        lineNumber: 8,
        columnNumber: 5
    }, this);
}
_c = WorkspaceError;
var _c;
__turbopack_context__.k.register(_c, "WorkspaceError");
if (typeof globalThis.$RefreshHelpers$ === 'object' && globalThis.$RefreshHelpers !== null) {
    __turbopack_context__.k.registerExports(__turbopack_context__.m, globalThis.$RefreshHelpers$);
}
}),"[project]/src/content/routes.ts [app-client] (ecmascript)",((__turbopack_context__) => {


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
if (typeof globalThis.$RefreshHelpers$ === 'object' && globalThis.$RefreshHelpers !== null) {
    __turbopack_context__.k.registerExports(__turbopack_context__.m, globalThis.$RefreshHelpers$);
}
})]);})()

//# sourceMappingURL=_0w5q-ejogg7ey._.js.map
## 1. SSF read contract

- [x] 1.1 Add server-side date and questionnaire-language filtering and exact rating and language summaries using the stored feedback.
- [x] 1.2 Verify the Studio-to-SSF identity path and enforce tenant and operator scoping on all review reads.
- [x] 1.3 Add bounded, local German translation for authorized detail reads, preserving the original and providing retry on failures.
- [x] 1.4 Test backward compatibility, tenant isolation, audit attribution, language filters and translation behavior.

## 2. Studio feedback review

- [x] 2.1 Add the two sidebar entries, scoped access rules, and the new overview and detail routes.
- [x] 2.2 Implement the overview, responsive list, empty and retry states, and URL-backed filters.
- [x] 2.3 Implement answer details, German translations under original text, and return to the filtered list.
- [x] 2.4 Verify desktop and mobile flows against the Figma design using synthetic data, and update the affected operator documentation.

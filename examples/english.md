# Internal linking cases

All URLs and measurements below describe fictional sites. For an offline calculation use the sample tables in the export guide.

## The new sale has no entrance

> Check the two tables for shop.example. Which page should the promotions team link to?

**Finding.** Home reaches Boots through a redirect. The sale listing and discounted boot link to each other. Each has one incoming hyperlink. Neither can be reached from Home. The metadata reference to Sale does not provide a visitor control.

**Change.** If the sale is active, link the home promotion to `/sale` with “Shop the sale”. Linking directly to one boot would make buyers open a product before they could see the selection.

**Acceptance.** In the model, the listing gains a path of one click and the boot gains a path of two. When the campaign goes live, verify that the banner works on mobile and desktop, both URLs return the intended pages, and the control disappears or changes when the offer ends. Repeat the crawl from Home. The model alone cannot confirm publication.

## Products available through an article

> Can we remove our guide to trail shoes without losing any product pages?

The catalog links to model A. A guide linked from the catalog leads to model B. The crawl shows no other way to reach B from the catalog. A category control labelled “More” was outside the crawl because it links to a URL with parameters.

| Check | Result and action |
|---|---|
| Remove the recorded link from the catalog to the guide | B loses its only observed path from that entrance. Confirm that no other route exists in the full navigation |
| Inspect the omitted portion | If it contains B, include its URL in the next crawl and rerun the comparison. If it does not, check the collection rule and stock status |
| Retest before retiring the guide | A buyer can browse to each active model through the catalog. Include every necessary listing page in the allowed set |

Removing one link tests a specific change. Retiring a whole page can remove other incoming and outgoing links. Model the relevant pairs together before drawing a conclusion.

## A language annotation returns 404

> Our report lists a 404 for a German translation. Where should we fix the menu?

First check the relation. Suppose the only reference to the old address is a `link rel="alternate" hreflang="de"` in the document head. A separate language selector already links to a working German version.

Confirm that the two pages are equivalent, then fix the template generating the alternate URL. Verify all participating versions and test the visible selector separately. No menu change is supported by this evidence.

## How many links need changing?

> The menu, an image and a mobile icon on one page link to `/old`. The image's alt is “Boots”. The icon has an accessible name but the export gives it an empty anchor. The target redirects permanently to the same collection at `/boots`.

**Three placements, one pair.** Check whether the template shares a URL setting. Update it once where possible. Retain the useful controls and verify the image label and the mobile icon in context. Recheck three direct links, one destination and the mobile action.

## The item page returns 200. Why does it send me back?

> Both listings link to `/old`. The report shows a 302 to `/item` and a parsed 200 there. It lists no HTTP redirect loop. Can we close the ticket?

**Keep it open.** The 200 response carries `Refresh: 0;url=/old`. A browser requests `/old` again. Stop the trace at that request. The HTTP chain and the subsequent navigation explain the same broken route. Check the response template with the owner. If the return is unintended, remove it and verify that both listings let someone select the intended variant and complete the action.

A second response might carry just `Refresh: 1`. There is no different destination to record. Test for a reload and loss of the visitor's selection before declaring the page usable.

"""Regenerate the three neutral sample PDFs (the web upload used to publish
this repo cannot carry binary files). Usage: python sample_docs/make_sample_pdfs.py"""
import os
import pymupdf as fitz

PAGES = {
 "solar_energy_basics.pdf": [
  "Solar Energy Basics - page 1\nSolar panels convert sunlight into electricity using photovoltaic cells. Most household panels use\nsilicon cells and have an efficiency between 15 and 22 percent.\nA typical residential rooftop system has between 15 and 25 panels. Each panel produces about\n350 to 450 watts under full sun.",
  "Solar Energy Basics - page 2\nAn inverter changes the direct current produced by the panels into alternating current used by\nhousehold appliances. String inverters are the cheapest option. Microinverters sit under each\npanel and keep working when one panel is shaded.\nBatteries are optional. A battery stores extra daytime energy for use in the evening, and a\ncommon home battery stores about 10 kilowatt-hours.",
  "Solar Energy Basics - page 3\nMaintenance is simple. Rinse the panels with water two or three times a year to remove dust and\nbird droppings. Do not use abrasive cleaners. Panels usually carry a 25 year performance\nwarranty, and inverters often carry a 10 to 12 year warranty.\nPanels work best facing south in the northern hemisphere with a tilt close to the latitude of the\nsite."
 ],
 "home_composting_guide.pdf": [
  "Home Composting Guide - page 1\nCompost is made from a mix of green materials and brown materials. Green materials are rich in\nnitrogen and include vegetable scraps, fruit peels and fresh grass clippings. Brown materials are\nrich in carbon and include dry leaves, cardboard and straw.\nA good starting ratio is about three parts brown material to one part green material by volume.",
  "Home Composting Guide - page 2\nKeep the pile as damp as a wrung-out sponge. Turn it once a week with a fork to add air. A pile\nthat smells like ammonia has too much green material, so add dry leaves. A pile that is dry and\ndoes not heat up needs water and more green material.\nA healthy pile warms to between 55 and 65 degrees Celsius in its first weeks.",
  "Home Composting Guide - page 3\nDo not add meat, fish, dairy, oils or pet waste to a home compost pile, because they attract pests\nand carry germs. Finished compost is dark, crumbly and smells like soil. It usually takes two to six\nmonths to finish, depending on the season and how often the pile is turned."
 ],
 "bicycle_maintenance.pdf": [
  "Bicycle Maintenance - page 1\nCheck tire pressure before every ride. Road bike tires usually need 80 to 110 psi, while mountain\nbike tires need 25 to 35 psi. The correct range is printed on the tire sidewall.\nTo fix a flat tire, remove the wheel, take out the tube, find the puncture, and check inside the tire\nfor the sharp object before fitting a new tube.",
  "Bicycle Maintenance - page 2\nClean and lubricate the chain every 200 to 300 kilometres, or sooner after riding in rain. Wipe the\nchain with a rag, apply one drop of lubricant to each link, and wipe off the extra.\nBrake pads should be replaced when the grooves in the rubber have worn away. Check that the\nbrake levers do not touch the handlebar when squeezed fully."
 ]
}

here = os.path.dirname(os.path.abspath(__file__))
for name, pages in PAGES.items():
    doc = fitz.open()
    for text in pages:
        page = doc.new_page()
        page.insert_textbox(fitz.Rect(54, 54, 540, 780), text, fontsize=11)
    doc.save(os.path.join(here, name))
    print("wrote", name)

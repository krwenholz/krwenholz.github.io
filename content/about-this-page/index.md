+++
title = "About this page"
# Shown at the bottom of the home page, not as a page of its own
[build]
  render = "never"
  list = "never"
+++

The map is Point Defiance Park in Tacoma, where I do a lot of my running. The
red line is my usual loop: in from the SAMI entrance, clockwise around Five
Mile Drive, then out on a trail to North Defiance Street. It's about 4.4 miles.

Scrolling the page runs the route. The top of the page is SAMI, the bottom is
Defiance Street, and the counter in the corner keeps the miles. On a big
screen the map is the header; on a phone it sits behind the words and follows
the runner around.

The shoreline and contour lines (every 5 metres) are traced from
[USGS lidar](https://www.usgs.gov/3d-elevation-program), and the route and
place names come from [OpenStreetMap](https://www.openstreetmap.org/copyright).
A small script turns them into a map once; [Hugo](https://gohugo.io/) rebuilds
the site daily so the GitHub activity stays fresh. The dots up top swap colour
palettes: the Base16 and Solarized themes I use everywhere else.

If your device asks for reduced motion, the map jumps instead of gliding and
the runner stops pulsing.

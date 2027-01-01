---
layout: page
title: Blog
permalink: /blog/
---

{% for post in site.posts %}
<article>
  <h2>
    <a href="{{ post.url | relative_url }}">{{ post.title | escape }}</a>
  </h2>
  <p>{{ post.date | date: "%Y-%m-%d" }}</p>
</article>
{% endfor %}
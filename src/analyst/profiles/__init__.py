"""Channel profiles: the source-specific grammar of one channel, implementing the profile port.

A profile depends only on the domain's value types and the ports it implements (architecture,
"Dependency rules"): it reads observations, yields facts, and holds no channel-independent deal
meaning. Another channel supplies another profile; the engine holds no branch per channel.
"""

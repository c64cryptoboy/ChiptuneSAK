'''
Exceptions for chiptune-sak library
'''


class ChiptuneSAKException(Exception):
    """
    Base class for all ChiptuneSAK exceptions.
    """
    pass


class ChiptuneSAKTypeError(ChiptuneSAKException):
    """
    Type error
    """
    pass


class ChiptuneSAKIOError(ChiptuneSAKException):
    """
    IO error
    """
    pass


class ChiptuneSAKValueError(ChiptuneSAKException, ValueError):
    """
    Value error
    """
    pass


class ChiptuneSAKQuantizationError(ChiptuneSAKException):
    """
    Quantization error
    """
    pass


class ChiptuneSAKPolyphonyError(ChiptuneSAKException):
    """
    Polyphony error
    """
    pass


class ChiptuneSAKContentError(ChiptuneSAKException):
    """
    Content error (such as no measures or no tracks)
    """
    pass


class ChiptuneSAKNotImplemented(ChiptuneSAKException):
    """
    Not implemented error
    """
    pass
